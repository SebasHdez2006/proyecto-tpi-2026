"""Dependencias de autenticación y autorización (INT-09, RN-21, RN-25, RNF-11).

- Usuario: JWT del IdP validado con JWKS + sesión viva en Redis (sid/jti).
- Servicio: Authorization: Bearer <api_key> validada contra clientes_servicio (Argon2id).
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
from app.core.errors import raise_err
from app.db.session import get_db
from app.models.domain import BitacoraAuditoria, ClienteServicio, Cuenta
from app.services import session_store

bearer = HTTPBearer(auto_error=False)
_ph = PasswordHasher()
_jwks_client = None


def _jwks():
    global _jwks_client
    if _jwks_client is None:
        _jwks_client = jwt.PyJWKClient(settings.auth_jwks_url)
    return _jwks_client


@dataclass
class Actor:
    kind: str                      # 'usuario' | 'servicio'
    sub: str = ""
    rol: str = ""
    cuenta_id: int | None = None
    servicio_id: int | None = None
    servicio_nombre: str = ""
    request_id: uuid.UUID | None = None

    @property
    def es_staff(self) -> bool:
        return self.rol in ("ENCARGADO", "ADMINISTRADOR")

    @property
    def es_admin(self) -> bool:
        return self.rol == "ADMINISTRADOR"


def _token_de(request: Request) -> str | None:
    auth = request.headers.get("authorization", "")
    return auth[7:] if auth.lower().startswith("bearer ") else None


def _validar_jwt(token: str) -> dict:
    try:
        if not settings.auth_jwks_url:
            if settings.integracion_modo != "STUB" or settings.app_entorno == "PRODUCCION":
                raise_err("ERR_CONFIGURACION_INVALIDA", "JWKS no configurado", 503)
            return jwt.decode(token, settings.auth_client_secret or "dev-secret",
                                algorithms=["HS256"], audience=settings.auth_audience,
                                options={"verify_aud": bool(settings.auth_audience)})
        key = _jwks().get_signing_key_from_jwt(token).key
        return jwt.decode(token, key, algorithms=["RS256"], audience=settings.auth_audience,
                          issuer=settings.auth_issuer or None, options={"verify_aud": bool(settings.auth_audience)})
    except jwt.ExpiredSignatureError:
        raise_err("ERR_TOKEN_EXPIRADO", "El token de acceso expiró")
    except jwt.InvalidTokenError:
        raise_err("ERR_TOKEN_INVALIDO", "El token de acceso es inválido")


def _claims_a_actor(claims: dict) -> tuple[str, str]:
    sub = claims.get("sub")
    rol = (claims.get("rol") or claims.get("role") or "").upper()
    if not sub:
        raise_err("ERR_TOKEN_INVALIDO", "El token no contiene sub")
    return sub, rol


def rid_de(request: Request) -> uuid.UUID | None:
    """X-Request-Id de la petición como UUID (bitácora.request_id es UUID);
    None si el cliente mandó un formato no-UUID o no hay request."""
    rid = getattr(request.state, "request_id", None)
    try:
        return uuid.UUID(str(rid)) if rid else None
    except (ValueError, AttributeError, TypeError):
        return None


def _actor_desde_cuenta(db: Session, sub: str, rol: str,
                        rid: uuid.UUID | None = None) -> Actor:
    cuenta = db.query(Cuenta).filter(Cuenta.sub == sub, Cuenta.activa.is_(True)).first()
    if not cuenta:
        raise_err("ERR_ACCESO_DENEGADO", "La cuenta no está activa")
    return Actor(kind="usuario", sub=sub, rol=rol or cuenta.rol, cuenta_id=cuenta.id,
                 request_id=rid or uuid.uuid4())


async def usuario_actual(request: Request, db: Session = Depends(get_db)) -> Actor:
    """Usuario autenticado. Dos credenciales válidas (BFF):

    - `Authorization: Bearer <jwt>`: valida firma/JWKS + jti no revocado + sesión viva.
    - Cookie `carne_sesion` (HttpOnly): contiene `sid`; la sesión vive en Redis.
    """
    token = _token_de(request)
    if token:
        claims = _validar_jwt(token)
        sub, rol = _claims_a_actor(claims)
        sid = request.cookies.get(settings.session_cookie_name) or claims.get("sid")
        jti = claims.get("jti")
        if jti and session_store.jti_revocado(jti):
            raise_err("ERR_TOKEN_REVOCADO", "El token fue revocado")
        if not sid or not session_store.sesion_activa(sid, jti, sub):
            raise_err("ERR_TOKEN_REVOCADO", "La sesión no existe o fue revocada")
        return _actor_desde_cuenta(db, sub, rol, rid_de(request))

    sid = (request.cookies.get(settings.session_cookie_name) or "").split(".")[0]
    if not sid:
        raise_err("ERR_NO_AUTENTICADO", "Falta el token de acceso o la cookie de sesión")
    raw = session_store._r().get(f"{session_store.PREFIJO_SESION}{sid}")
    if not raw:
        raise_err("ERR_TOKEN_REVOCADO", "La sesión expiró o fue revocada", 401)
    import json as _json
    data = _json.loads(raw)
    return _actor_desde_cuenta(db, data["sub"], data.get("rol", ""), rid_de(request))


async def servicio_actual(request: Request, db: Session = Depends(get_db)) -> Actor:
    """Cliente de servicio (INT-03/05/08): Bearer = api_key hasheada en clientes_servicio."""
    token = _token_de(request)
    if not token:
        raise_err("ERR_NO_AUTENTICADO", "Falta la credencial de servicio")
    cli = db.query(ClienteServicio).filter(ClienteServicio.activo.is_(True)).all()
    for c in cli:
        try:
            _ph.verify(c.credencial_hash, token)
            return Actor(kind="servicio", servicio_id=c.id, servicio_nombre=c.nombre,
                         request_id=rid_de(request) or uuid.uuid4())
        except VerifyMismatchError:
            continue
        except Exception:
            continue
    raise_err("ERR_CREDENCIAL_SERVICIO_INVALIDA", "Credencial de servicio inválida o revocada")


def exigir_roles(*roles: str):
    def dep(actor: Actor = Depends(usuario_actual)) -> Actor:
        if actor.rol not in roles:
            raise_err("ERR_ACCESO_DENEGADO", f"Se requiere rol {' o '.join(roles)}")
        return actor
    return dep


def exigir_staff(actor: Actor = Depends(usuario_actual)) -> Actor:
    if not actor.es_staff:
        raise_err("ERR_ACCESO_DENEGADO", "Se requiere rol Encargado o Administrador")
    return actor


def exigir_admin(actor: Actor = Depends(usuario_actual)) -> Actor:
    if not actor.es_admin:
        raise_err("ERR_ACCESO_DENEGADO", "Se requiere rol Administrador")
    return actor


def titular_del_actor(actor: Actor, db: Session) -> "Titular":
    """RN-25: titular_id se resuelve del token, nunca del cuerpo."""
    from app.models.domain import Titular
    c = db.query(Cuenta).filter(Cuenta.id == actor.cuenta_id).first()
    if not c or not c.titular_id:
        raise_err("ERR_ACCESO_DENEGADO", "La cuenta no tiene titular asociado")
    t = db.query(Titular).filter(Titular.id == c.titular_id).first()
    if not t:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "Titular no encontrado")
    return t


async def cualquiera_auth(request: Request, db: Session = Depends(get_db)) -> Actor:
    """Usuario o servicio (para endpoints compartidos)."""
    from app.core.errors import ApiError
    try:
        return await usuario_actual(request, db)
    except ApiError as e:
        if e.http not in (401, 403):
            raise
    return await servicio_actual(request, db)
