"""Dependencias de autenticación y autorización (INT-09, RN-21, RN-25, RNF-11).

Dos tipos de actor conviven en la API:

- **Usuario**: JWT del IdP validado con JWKS + sesión viva en Redis (sid/jti).
  Se autentica por ``Authorization: Bearer <jwt>`` o por la cookie HttpOnly
  ``carne_sesion`` que porta el ``sid`` (patrón BFF: el navegador nunca ve
  los tokens, solo la cookie).
- **Servicio**: ``Authorization: Bearer <api_key>`` validada contra la tabla
  ``clientes_servicio`` con hash Argon2id (RN-21: nunca texto plano).

Las dependencias ``usuario_actual``, ``servicio_actual``, ``exigir_staff``,
``exigir_admin`` y ``cualquiera_auth`` se inyectan en los routers con
``Depends(...)``; ``titular_del_actor`` resuelve el titular del usuario
siempre desde la cuenta autenticada (RN-25: nunca del cuerpo del request).
"""
import uuid
from dataclasses import dataclass

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import ApiError, raise_err
from app.core.tls import trusted_ssl_context
from app.db.session import get_db
from app.models.domain import BitacoraAuditoria, ClienteServicio, Cuenta
from app.services import session_store

# HTTPBearer con auto_error=False para poder leer la cabecera a mano y
# responder con nuestro formato de error en vez del 403 por defecto de
# FastAPI (los endpoints deciden si el token es obligatorio).
bearer = HTTPBearer(auto_error=False)

# Hasher Argon2id para verificar las api_key de clientes_servicio (RN-21,
# RNF-04). Una sola instancia: el hasher es thread-safe y reutilizable.
_ph = PasswordHasher()

# Cliente JWKS perezoso: se crea la primera vez que hay que verificar un
# token (evita romper el arranque cuando aún no hay IdP configurado) y se
# reutiliza porque PyJWKClient cachea las claves.
_jwks_client = None


def _jwks():
    """Devuelve el cliente JWKS singleton, creándolo si es la primera vez."""
    global _jwks_client
    if _jwks_client is None:
        _jwks_client = jwt.PyJWKClient(settings.auth_jwks_url,
                                       ssl_context=trusted_ssl_context())
    return _jwks_client


@dataclass
class Actor:
    """Identidad autenticada de quien hace la petición.

    Se construye en las dependencias de auth y viaja por toda la request:
    los routers lo usan para autorización (``es_staff``/``es_admin``), la
    bitácora lo usa para registrar quién actuó, y los servicios lo reciben
    para propagar la IP y el request_id.
    """
    kind: str                      # 'usuario' | 'servicio'
    sub: str = ""                  # subject OIDC (usuarios); vacío en servicios
    rol: str = ""                  # ROL RBAC: ESTUDIANTE/DOCENTE/EMPLEADO/ENCARGADO/ADMINISTRADOR
    cuenta_id: int | None = None   # FK a cuentas.id (solo usuarios)
    servicio_id: int | None = None # FK a clientes_servicio.id (solo servicios)
    servicio_nombre: str = ""      # nombre del cliente de servicio (COLECTURIA, ...)
    request_id: uuid.UUID | None = None  # correlación con logs y bitácora

    @property
    def es_staff(self) -> bool:
        """True si el rol puede operar la ventanilla (ENCARGADO o ADMINISTRADOR)."""
        return self.rol in ("ENCARGADO", "ADMINISTRADOR")

    @property
    def es_admin(self) -> bool:
        """True solo para ADMINISTRADOR (endpoints de configuración y bitácora)."""
        return self.rol == "ADMINISTRADOR"


def _token_de(request: Request) -> str | None:
    """Extrae el Bearer token de la cabecera Authorization, si lo hay.

    Acepta cualquier capitalización de "bearer " y devuelve None cuando la
    cabecera falta o tiene otro esquema (p. ej. Basic).
    """
    auth = request.headers.get("authorization", "")
    return auth[7:] if auth.lower().startswith("bearer ") else None


def _validar_jwt(token: str) -> dict:
    """Valida la firma y claims del access token OIDC.

    - Con ``auth_jwks_url`` configurada: verifica RS256 contra el JWKS del
      IdP, el ``aud`` esperado y el ``iss`` si está definido.
    - Sin JWKS (solo DESARROLLO/PRUEBAS con STUB y sin issuer real): cae a un fallback HS256
      con el client_secret, que es como ``_dev_token`` firma los tokens de
      desarrollo. En PRODUCCION o con integraciones REAL es un 503, nunca un
      bypass silencioso.

    Raises:
        ApiError: ERR_CONFIGURACION_INVALIDA (503), ERR_TOKEN_EXPIRADO (401)
            o ERR_TOKEN_INVALIDO (401) según el caso.
    """
    try:
        if not settings.auth_jwks_url:
            # Sin JWKS no hay IdP real que verificar: solo se admite el token
            # de desarrollo HS256, y jamás en PRODUCCION ni con modo REAL.
            if (settings.integracion_modo != "STUB"
                    or settings.app_entorno == "PRODUCCION"
                    or settings.app_env_mode == "INTERNET"
                    or settings.auth_issuer):
                raise_err("ERR_CONFIGURACION_INVALIDA", "JWKS no configurado", 503)
            return jwt.decode(token, settings.auth_client_secret or "dev-secret",
                                algorithms=["HS256"], audience=settings.auth_audience,
                                options={"verify_aud": bool(settings.auth_audience)})
        # Camino real: la clave pública sale del JWKS del IdP por el kid del
        # token; PyJWKClient la cachea y refresca si el IdP rota claves.
        key = _jwks().get_signing_key_from_jwt(token).key
        return jwt.decode(token, key, algorithms=["RS256"], audience=settings.auth_audience,
                          issuer=settings.auth_issuer or None, options={"verify_aud": bool(settings.auth_audience)})
    except jwt.ExpiredSignatureError:
        raise_err("ERR_TOKEN_EXPIRADO", "El token de acceso expiró")
    except jwt.InvalidTokenError:
        raise_err("ERR_TOKEN_INVALIDO", "El token de acceso es inválido")


def _claims_a_actor(claims: dict) -> tuple[str, str, str]:
    """Extrae (issuer, sub, rol) de los claims del JWT ya validado.

    Acepta ``rol`` o ``role`` (los IdP no siempre usan el mismo nombre) y lo
    normaliza a mayúsculas. Sin ``sub`` el token no identifica a nadie → 401.
    """
    sub = claims.get("sub")
    issuer = claims.get("iss") or "LOCAL"
    rol = (claims.get("rol") or claims.get("role") or "").upper()
    if not isinstance(sub, str) or not sub:
        raise_err("ERR_TOKEN_INVALIDO", "El token no contiene sub válido")
    if not isinstance(issuer, str) or not issuer:
        raise_err("ERR_TOKEN_INVALIDO", "El token no contiene issuer válido")
    return issuer, sub, rol


def rid_de(request: Request) -> uuid.UUID | None:
    """X-Request-Id de la petición como UUID (bitácora.request_id es UUID);
    None si el cliente mandó un formato no-UUID o no hay request."""
    rid = getattr(request.state, "request_id", None)
    try:
        return uuid.UUID(str(rid)) if rid else None
    except (ValueError, AttributeError, TypeError):
        return None


def _actor_desde_cuenta(db: Session, issuer: str, sub: str, rol: str,
                        rid: uuid.UUID | None = None) -> Actor:
    """Resuelve el Actor usuario a partir del ``sub`` del token.

    Busca la cuenta activa por ``issuer`` + ``sub``; si no existe o está inactiva el
    acceso se deniega (una cuenta dada de baja en el IdP no puede seguir
    operando aunque su JWT no haya expirado). El rol efectivo es el del
    token se ignora para RBAC; el rol almacenado en la cuenta es la fuente local.
    """
    cuenta = db.query(Cuenta).filter(Cuenta.issuer == issuer, Cuenta.sub == sub,
                                     Cuenta.activa.is_(True)).first()
    if not cuenta:
        raise_err("ERR_ACCESO_DENEGADO", "La cuenta no está activa")
    # La cuenta local es la fuente de verdad RBAC; el IdP autentica identidad,
    # pero sus claims no pueden elevar el rol asignado localmente.
    return Actor(kind="usuario", sub=sub, rol=cuenta.rol, cuenta_id=cuenta.id,
                 request_id=rid or uuid.uuid4())


async def usuario_actual(request: Request, db: Session = Depends(get_db)) -> Actor:
    """Usuario autenticado. Dos credenciales válidas (BFF):

    - `Authorization: Bearer <jwt>`: valida firma/JWKS + jti no revocado + sesión viva.
    - Cookie `carne_sesion` (HttpOnly): contiene `sid`; la sesión vive en Redis.

    Es la dependencia que protegen la mayoría de endpoints de usuario y
    staff. El flujo con Bearer valida además que el ``jti`` del access token
    no esté revocado y que la sesión Redis correspondiente siga viva y
    corresponda al mismo ``sub``; el flujo con cookie confía en la sesión
    Redis directamente (el sid es inadivinable: UUID v4).
    """
    token = _token_de(request)
    if token:
        # --- Vía Bearer: token OIDC en la cabecera ---
        try:
            claims = _validar_jwt(token)
        except ApiError as e:
            # Una api_key de servicio (RN-21) no es un JWT: si el Bearer
            # resulta ser una credencial de servicio VÁLIDA, el error no es
            # "token inválido" sino "este servicio no puede usar endpoints
            # de usuario" → 403, más preciso para el integrador (RN-21).
            if e.error_code == "ERR_TOKEN_INVALIDO" and _servicio_por_key(db, token):
                raise_err("ERR_ACCESO_DENEGADO",
                          "Los servicios de integración no acceden a endpoints de usuario", 403)
            raise
        issuer, sub, rol = _claims_a_actor(claims)
        # El sid puede venir en la cookie o como claim del propio token
        # (algunos IdP lo emiten); sin sid no hay sesión que consultar.
        sid = request.cookies.get(settings.session_cookie_name) or claims.get("sid")
        jti = claims.get("jti")
        # Un jti revocado (logout o renovación) invalida el token aunque su
        # firma y expiración sigan siendo correctas.
        if jti and session_store.jti_revocado(jti):
            raise_err("ERR_TOKEN_REVOCADO", "El token fue revocado")
        # La sesión Redis debe existir, pertenecer al mismo sub y — si el
        # token trae jti — coincidir con el jti registrado (rotación).
        if not sid or not session_store.sesion_activa(sid, jti, sub, issuer):
            raise_err("ERR_TOKEN_REVOCADO", "La sesión no existe o fue revocada")
        return _actor_desde_cuenta(db, issuer, sub, rol, rid_de(request))

    # --- Vía cookie: solo el sid viaja al navegador (BFF) ---
    # El valor de la cookie es "sid.firma": nos quedamos con la parte del sid
    # (antes del punto) y el resto se ignora.
    sid = (request.cookies.get(settings.session_cookie_name) or "").split(".")[0]
    if not sid:
        raise_err("ERR_NO_AUTENTICADO", "Falta el token de acceso o la cookie de sesión")
    # La sesión vive en Redis bajo sesion:{sid}; sin ella la cookie es
    # inútil (expiró, se cerró sesión o Redis se reinició).
    raw = session_store._r().get(f"{session_store.PREFIJO_SESION}{sid}")
    if not raw:
        raise_err("ERR_TOKEN_REVOCADO", "La sesión expiró o fue revocada", 401)
    # Import perezoso de json para no ensuciar el encabezado (se usa una vez).
    import json as _json
    data = _json.loads(raw)
    return _actor_desde_cuenta(db, data.get("issuer", "LOCAL"), data["sub"],
                               data.get("rol", ""), rid_de(request))


def _servicio_por_key(db: Session, token: str):
    """Devuelve el ClienteServicio activo cuya api_key coincide con ``token``.

    Recorre las filas activas probando el hash Argon2id de cada una (no hay
    índice posible sobre un hash, RN-21); None si ninguna coincide. Lo usan
    ``servicio_actual`` y la distinción 401-vs-403 de ``usuario_actual``.
    """
    cli = db.query(ClienteServicio).filter(ClienteServicio.activo.is_(True)).all()
    for c in cli:
        try:
            _ph.verify(c.credencial_hash, token)
            return c
        except VerifyMismatchError:
            continue
        except Exception:
            continue
    return None


async def servicio_actual(request: Request, db: Session = Depends(get_db)) -> Actor:
    """Cliente de servicio (INT-03/05/08): Bearer = api_key hasheada en clientes_servicio.

    A diferencia del usuario, el servicio no tiene JWT ni sesión: su
    credencial es una api_key de un solo uso por petición que se compara
    contra el hash Argon2id de cada cliente activo (RN-21). Se recorren las
    filas porque Argon2id es deliberadamente lento y no hay índice posible
    sobre un hash.
    """
    token = _token_de(request)
    if not token:
        # Credencial ausente en un endpoint de servicio: el código canónico
        # es ERR_CREDENCIAL_SERVICIO_INVALIDA (cubrel a ausente, incorrecta
        # y revocada — EF-06/RN-21), no el ERR_NO_AUTENTICADO de usuarios.
        raise_err("ERR_CREDENCIAL_SERVICIO_INVALIDA", "Falta la credencial de servicio")
    c = _servicio_por_key(db, token)
    if c is None:
        raise_err("ERR_CREDENCIAL_SERVICIO_INVALIDA", "Credencial de servicio inválida o revocada")
    return Actor(kind="servicio", servicio_id=c.id, servicio_nombre=c.nombre,
                 request_id=rid_de(request) or uuid.uuid4())


def exigir_roles(*roles: str):
    """Factory de dependencia: exige que el usuario tenga uno de los roles dados.

    Devuelve una función ``dep`` lista para ``Depends(...)`` que primero
    autentica como usuario y luego verifica el rol. Ejemplo de uso:
    ``actor: Actor = Depends(exigir_roles("ENCARGADO", "ADMINISTRADOR"))``.
    """
    def dep(actor: Actor = Depends(usuario_actual)) -> Actor:
        if actor.rol not in roles:
            raise_err("ERR_ACCESO_DENEGADO", f"Se requiere rol {' o '.join(roles)}")
        return actor
    return dep


def exigir_staff(actor: Actor = Depends(usuario_actual)) -> Actor:
    """Dependencia: solo ENCARGADO o ADMINISTRADOR (operación de ventanilla)."""
    if not actor.es_staff:
        raise_err("ERR_ACCESO_DENEGADO", "Se requiere rol Encargado o Administrador")
    return actor


def exigir_admin(actor: Actor = Depends(usuario_actual)) -> Actor:
    """Dependencia: solo ADMINISTRADOR (configuración, bitácora)."""
    if not actor.es_admin:
        raise_err("ERR_ACCESO_DENEGADO", "Se requiere rol Administrador")
    return actor


def titular_del_actor(actor: Actor, db: Session) -> "Titular":
    """RN-25: titular_id se resuelve del token, nunca del cuerpo.

    Sigue la cadena cuenta → titular: la cuenta del actor debe existir y
    tener ``titular_id`` asignado (el personal sin expediente —ENCARGADO,
    ADMINISTRADOR— no tiene titular y recibe 403). Import perezoso de
    Titular para evitar el ciclo models↔deps.
    """
    from app.models.domain import Titular
    c = db.query(Cuenta).filter(Cuenta.id == actor.cuenta_id).first()
    if not c or not c.titular_id:
        raise_err("ERR_ACCESO_DENEGADO", "La cuenta no tiene titular asociado")
    t = db.query(Titular).filter(Titular.id == c.titular_id).first()
    if not t:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "Titular no encontrado")
    return t


async def cualquiera_auth(request: Request, db: Session = Depends(get_db)) -> Actor:
    """Usuario o servicio (para endpoints compartidos).

    Intenta primero la autenticación de usuario; solo si falla con 401/403
    (credencial ausente o inválida) prueba la de servicio. Otros errores
    (p. ej. 503 de BD) se propagan tal cual en vez de enmascararse.
    """
    from app.core.errors import ApiError
    try:
        return await usuario_actual(request, db)
    except ApiError as e:
        if e.http not in (401, 403):
            raise
        user_err = e
    try:
        return await servicio_actual(request, db)
    except ApiError:
        # Si ninguna credencial sirvió, el error que ve el cliente es el del
        # canal de usuario (ERR_NO_AUTENTICADO/ERR_TOKEN_*): el endpoint
        # compartido se consume sobre todo desde la PWA y ese es el código
        # que las suites DS-09.x esperan para credenciales inválidas.
        raise user_err
