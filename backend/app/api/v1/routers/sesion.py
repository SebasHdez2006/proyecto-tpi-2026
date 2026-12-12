"""Sesión (INT-09, CU-06): canje OIDC, consulta, renovación y cierre.

Implementa el patrón BFF (Backend For Frontend, AJ-20): los tokens del IdP
nunca llegan al navegador. La PWA solo recibe una cookie HttpOnly de sesión;
FastAPI valida el ID token y guarda el estado de sesión en Redis. El flujo
Campus usa un TTL local y no depende de refresh tokens.

Endpoints:
- ``POST /sesion`` — canje del código de autorización → crea sesión.
- ``POST /sesion/oidc/inicio`` — inicia el flujo OIDC con state/nonce/PKCE.
- ``GET /sesion/actual`` — datos de la sesión vigente.
- ``POST /sesion/renovar`` — compatibilidad con proveedores que dan refresh token.
- ``POST /sesion/cierre`` — revoca la sesión local.
- ``GET /salud`` — healthcheck ligero de la BD.
"""
import base64
import hashlib
import hmac
import logging
import secrets
import time
import uuid
from urllib.parse import urlencode

import httpx
import jwt as pyjwt
from fastapi import APIRouter, Body, Depends, Request, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import Actor, _jwks, rid_de, usuario_actual
from app.core.errors import raise_err
from app.core.tls import trusted_ssl_context
from app.db.session import get_db
from app.models.domain import Cuenta, Titular
from app.services import externals, request_ctx, session_store, util

# Router del dominio sesión: agrupa los endpoints bajo /api/v1/sesion*.
router = APIRouter(tags=["sesion"])


class CanjeIn(BaseModel):
    """Código y state del callback; el verifier real nunca llega al navegador."""
    code: str
    state: str = ""
    code_verifier: str = ""        # solo para el login manual STUB
    redirect_uri: str = ""         # solo compatibilidad con el login manual STUB


class InicioOidcIn(BaseModel):
    """Opciones para iniciar una autorización OIDC."""
    forzar_login: bool = False


class CierreIn(BaseModel):
    """Body opcional de POST /sesion/cierre."""
    post_logout_redirect_uri: str = ""   # a dónde vuelve el navegador tras el logout del IdP


_ROLES_CAMPUS = {
    "G02_ADMIN": "ADMINISTRADOR",
    "G02_ENCARGADO": "ENCARGADO",
    "DOCENTE": "DOCENTE",
    "ESTUDIANTE": "ESTUDIANTE",
}


def _rol_local_campus(claims: dict) -> str | None:
    """Mapea un único rol Campus reconocido desde claims ya verificados."""
    candidatos = []
    for clave in ("roles", "role", "rol", "groups"):
        valor = claims.get(clave)
        if isinstance(valor, str):
            candidatos.append(valor)
        elif isinstance(valor, (list, tuple, set)):
            candidatos.extend(x for x in valor if isinstance(x, str))
    realm = claims.get("realm_access")
    if isinstance(realm, dict) and isinstance(realm.get("roles"), list):
        candidatos.extend(x for x in realm["roles"] if isinstance(x, str))
    mapeados = {
        _ROLES_CAMPUS[rol.rsplit("/", 1)[-1].strip().upper()]
        for rol in candidatos if rol.rsplit("/", 1)[-1].strip().upper() in _ROLES_CAMPUS
    }
    return next(iter(mapeados)) if len(mapeados) == 1 else None


def _cookie_flags() -> dict:
    """Flags de seguridad comunes a las cookies de sesión.

    - ``httponly``: el JS del navegador no puede leerlas (robo por XSS).
    - ``secure``: solo viajan por HTTPS — activado únicamente en modo INTERNET;
      en INTRANET el despliegue puede ser HTTP interno.
    - ``samesite=strict``: el navegador no las envía en requests de terceros
      (anti-CSRF); el frontend y la API comparten sitio/origen.
    """
    return {"httponly": True, "secure": settings.app_env_mode == "INTERNET",
            "samesite": "strict", "path": "/"}


async def _canjear_en_idp(code: str, verifier: str, redirect_uri: str = "",
                          nonce: str = "",
                          http_client: httpx.AsyncClient | None = None) -> dict:
    """Canjea el código y valida el ID token firmado por el IdP.

    En STUB (nunca en PRODUCCION) emite un token de desarrollo HS256 para que el
    flujo completo sea ejercitable sin IdP real.

    El flujo real exige firma, issuer, audience, expiración y nonce válidos.
    """
    if not settings.identidad_api_url:
        # Sin IdP configurado solo queda el camino STUB: un "código" con
        # formato "sub|..." produce un JWT HS256 de desarrollo firmado con
        # el client_secret (o 'dev-secret'). En REAL/PRODUCCION es 503.
        if (settings.integracion_modo == "STUB"
                and settings.app_entorno != "PRODUCCION"
                and settings.app_env_mode != "INTERNET"
                and not settings.auth_issuer
                and not settings.auth_jwks_url):
            sub = code.split("|")[0] or code
            # Escenarios del IdP simulados vía stubs_map (EF-05): timeout →
            # 503 ERR_IDENTIDAD_NO_DISPONIBLE; rechazado → 401, igual que un
            # IdP real que niega el canje. Las suites ST-01 los ejercitan.
            esc = externals.escenario_stubs("identidad", sub)
            if esc in ("timeout", "invalido"):
                raise_err("ERR_IDENTIDAD_NO_DISPONIBLE", f"El IdP no responde (stub {esc})", 503)
            if esc == "rechazado":
                raise_err("ERR_NO_AUTENTICADO", "El IdP rechazó la autenticación", 401)
            jti = str(uuid.uuid4())
            exp = int(time.time()) + settings.auth_access_ttl_min * 60
            return {"access_token": _dev_token(sub, "", jti, exp),
                    "refresh_token": f"dev-rt-{uuid.uuid4()}"}
        raise_err("ERR_IDENTIDAD_NO_DISPONIBLE", "IdP no configurado", 503)
    data = {"grant_type": "authorization_code", "code": code,
            "code_verifier": verifier,
            "redirect_uri": redirect_uri or settings.auth_redirect_uri}
    auth = None
    if settings.auth_client_auth_method.lower() == "basic":
        auth = (settings.auth_client_id, settings.auth_client_secret)
    else:
        data["client_id"] = settings.auth_client_id
        data["client_secret"] = settings.auth_client_secret
    # Campus usa client_secret_basic; otros IdP pueden configurar client_secret_post.
    rid = request_ctx.request_id.get()
    headers = {"X-Request-Id": rid} if rid else {}
    token_started = time.perf_counter()
    try:
        if http_client is not None:
            r = await http_client.post(f"{settings.identidad_api_url}/token",
                                       data=data, auth=auth, headers=headers)
        else:
            # Compatibilidad con llamadas aisladas y pruebas que no crean la app.
            async with httpx.AsyncClient(timeout=settings.integracion_timeout_ms / 1000,
                                         verify=trusted_ssl_context()) as cli:
                r = await cli.post(f"{settings.identidad_api_url}/token",
                                   data=data, auth=auth, headers=headers)
    except httpx.HTTPError:
        logging.getLogger("uvicorn.error").warning(
            "OIDC token_exchange_failed request_id=%s elapsed_ms=%d",
            rid or "-", round((time.perf_counter() - token_started) * 1000),
        )
        raise_err("ERR_IDENTIDAD_NO_DISPONIBLE", "El IdP no responde", 503)
    token_ms = round((time.perf_counter() - token_started) * 1000)
    if r.status_code != 200:
        logging.getLogger("uvicorn.error").info(
            "OIDC token_rejected request_id=%s status=%d elapsed_ms=%d",
            rid or "-", r.status_code, token_ms,
        )
        # 400/401 del IdP (código expirado, verifier incorrecto...) se traduce
        # a un 401 genérico: no se filtran detalles del IdP al cliente.
        raise_err("ERR_NO_AUTENTICADO", "El IdP rechazó el canje del código", 401)
    tokens = r.json()
    id_token = tokens.get("id_token")
    if not id_token:
        raise_err("ERR_NO_AUTENTICADO", "El IdP no devolvió un ID token", 401)
    jwks_started = time.perf_counter()
    try:
        key = _jwks().get_signing_key_from_jwt(id_token).key
    except Exception:
        logging.getLogger("uvicorn.error").warning(
            "OIDC jwks_lookup_failed request_id=%s token_ms=%d elapsed_ms=%d",
            rid or "-", token_ms,
            round((time.perf_counter() - jwks_started) * 1000),
        )
        raise_err("ERR_IDENTIDAD_NO_DISPONIBLE", "No se pudo consultar la clave del IdP", 503)
    jwks_ms = round((time.perf_counter() - jwks_started) * 1000)
    jwt_started = time.perf_counter()
    try:
        claims = pyjwt.decode(
            id_token, key, algorithms=["RS256"],
            audience=settings.auth_audience,
            issuer=settings.auth_issuer or None,
            options={"require": ["exp", "iat", "iss", "sub", "aud"]},
        )
    except pyjwt.InvalidTokenError:
        raise_err("ERR_NO_AUTENTICADO", "El ID token del IdP no es válido", 401)
    logging.getLogger("uvicorn.error").info(
        "OIDC token_verified request_id=%s token_ms=%d jwks_ms=%d jwt_ms=%d",
        rid or "-", token_ms, jwks_ms,
        round((time.perf_counter() - jwt_started) * 1000),
    )
    if not nonce or not hmac.compare_digest(str(claims.get("nonce", "")), nonce):
        raise_err("ERR_NO_AUTENTICADO", "El nonce del ID token no coincide", 401)
    aud = claims.get("aud")
    if isinstance(aud, list) and len(aud) > 1 and claims.get("azp") != settings.auth_client_id:
        raise_err("ERR_NO_AUTENTICADO", "El ID token no corresponde a este cliente", 401)
    return {"id_claims": claims}


def _base64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _dev_token(sub: str, rol: str, jti: str, exp: int) -> str:
    """Token HS256 de desarrollo cuando no hay JWKS configurado (solo DESARROLLO/PRUEBAS)."""
    return pyjwt.encode({"sub": sub, "rol": rol, "jti": jti, "aud": settings.auth_audience,
                         "iss": settings.auth_issuer or "LOCAL",
                         "exp": exp, "iat": int(time.time())},
                        settings.auth_client_secret or "dev-secret", algorithm="HS256")


@router.post("/sesion/oidc/inicio")
async def iniciar_oidc(response: Response,
                       body: InicioOidcIn | None = None):
    """Crea state, nonce y PKCE en Redis y devuelve la URL de autorización."""
    if not all((settings.identidad_api_url, settings.auth_issuer,
                settings.auth_jwks_url, settings.auth_audience,
                settings.auth_client_id, settings.auth_client_secret,
                settings.auth_redirect_uri)):
        raise_err("ERR_IDENTIDAD_NO_DISPONIBLE", "OIDC no está configurado", 503)
    state = secrets.token_urlsafe(32)
    nonce = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(64)
    binding = secrets.token_urlsafe(32)
    challenge = _base64url(hashlib.sha256(verifier.encode()).digest())
    if not session_store.guardar_transaccion_oidc(
            state, verifier, nonce, binding, settings.oidc_transaction_ttl_seconds):
        raise_err("ERR_IDENTIDAD_NO_DISPONIBLE", "No se pudo iniciar el flujo OIDC", 503)
    response.set_cookie(
        "carne_oidc_tx", binding,
        max_age=settings.oidc_transaction_ttl_seconds,
        httponly=True, secure=settings.app_env_mode == "INTERNET",
        samesite="lax", path="/api/v1/sesion",
    )
    params = {
        "client_id": settings.auth_client_id,
        "redirect_uri": settings.auth_redirect_uri,
        "response_type": "code",
        "scope": "openid profile email",
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "state": state,
        "nonce": nonce,
    }
    # Tras un rechazo local (p. ej. correo sin cuenta activa), el IdP puede
    # reutilizar su sesión SSO y devolver el mismo usuario sin mostrar el
    # formulario. `prompt=login` permite probar con otra cuenta sin depender
    # de un logout global, que Campus no ofrece.
    if body and body.forzar_login:
        params["prompt"] = "login"
    response.headers["Cache-Control"] = "no-store"
    return {"authorization_url": f"{settings.identidad_api_url.rstrip('/')}/authorize?{urlencode(params)}"}


@router.post("/sesion", status_code=201)
async def crear_sesion(body: CanjeIn, request: Request, response: Response, db: Session = Depends(get_db)):
    """Canjea el código OIDC y crea la sesión (CU-06).

    Pasos: canje en el IdP → valida que la cuenta exista y esté activa en
    ``cuentas`` → crea ``sesion:{sid}`` en Redis → pone la cookie
    ``carne_sesion`` HttpOnly → registra ``SESION_CREADA`` en bitácora →
    responde rol+expiración. También exige expediente activo si la cuenta
    está vinculada a un titular.
    """
    if settings.identidad_api_url:
        binding = request.cookies.get("carne_oidc_tx", "")
        transaccion = session_store.consumir_transaccion_oidc(body.state, binding) \
            if body.state and binding else None
        response.delete_cookie("carne_oidc_tx", path="/api/v1/sesion")
        if not transaccion:
            raise_err("ERR_NO_AUTENTICADO", "El intento OIDC expiró o no coincide", 401)
        resultado = await _canjear_en_idp(
            body.code, transaccion["verifier"], settings.auth_redirect_uri,
            transaccion["nonce"],
            http_client=getattr(request.app.state, "oidc_http_client", None),
        )
        claims = resultado["id_claims"]
        jti = str(uuid.uuid4())  # jti local; el ID token no se expone al cliente
    else:
        tokens = await _canjear_en_idp(body.code, body.code_verifier, body.redirect_uri)
        # El token de desarrollo solo se usa en el flujo manual STUB.
        claims = pyjwt.decode(tokens.get("access_token", ""), options={"verify_signature": False})
        jti = claims.get("jti") or str(uuid.uuid4())
    sub = claims.get("sub")
    issuer = claims.get("iss") or "LOCAL"
    rol_campus = None
    if settings.identidad_api_url:
        if not isinstance(issuer, str) or issuer != settings.auth_issuer:
            raise_err("ERR_NO_AUTENTICADO", "El emisor del ID token no es válido", 401)
        rol_campus = _rol_local_campus(claims)
        if not rol_campus:
            raise_err("ERR_ACCESO_DENEGADO", "La cuenta no tiene un rol Campus reconocido", 403)
    else:
        # El emisor LOCAL queda reservado al flujo manual STUB.
        issuer = "LOCAL"
    if not isinstance(sub, str) or not sub:
        raise_err("ERR_NO_AUTENTICADO", "El ID token no identifica una cuenta", 401)
    cuenta = db.query(Cuenta).filter(Cuenta.issuer == issuer, Cuenta.sub == sub,
                                     Cuenta.activa.is_(True)).first()
    if not cuenta and settings.integracion_modo == "STUB" and settings.app_entorno != "PRODUCCION":
        # STUB: también se acepta el identificador del titular como alias del sub
        # (los subs reales los emitiría el IdP; en pruebas facilita entrar como ST24001).
        t = db.query(Titular).filter(Titular.identificador == sub).first()
        if t:
            cuenta = db.query(Cuenta).filter(Cuenta.titular_id == t.id,
                                             Cuenta.activa.is_(True)).first()
            if cuenta:
                sub = cuenta.sub
    if not cuenta:
        # Token válido pero sin cuenta activa en la BD: acceso denegado.
        # Cubre cuentas inactivadas localmente aunque el IdP siga emitiendo tokens.
        raise_err("ERR_ACCESO_DENEGADO", "La cuenta no existe o está inactiva", 403)
    if rol_campus and cuenta.rol != rol_campus:
        raise_err("ERR_ACCESO_DENEGADO", "El rol Campus no coincide con la cuenta local", 403)
    if cuenta.titular_id is not None:
        titular = db.query(Titular).filter(
            Titular.id == cuenta.titular_id, Titular.estado == "ACTIVO").first()
        if not titular:
            raise_err("ERR_ACCESO_DENEGADO", "El expediente local no está activo", 403)
    elif cuenta.rol not in ("ENCARGADO", "ADMINISTRADOR"):
        raise_err("ERR_ACCESO_DENEGADO", "La cuenta no tiene un titular activo", 403)
    # sid = UUID v4 inadivinable: es la credencial que viaja en la cookie.
    sid = str(uuid.uuid4())
    session_store.crear_sesion(sid, sub, cuenta.rol, jti,
                               ttl=settings.session_ttl_seconds, issuer=issuer)
    cuenta.ultimo_acceso_en = func_now()
    db.commit()
    # Campus no entrega refresh token; la sesión local tiene un TTL explícito.
    max_age = settings.session_ttl_seconds
    response.set_cookie(settings.session_cookie_name, f"{sid}.f", max_age=max_age, **_cookie_flags())
    response.delete_cookie("carne_rt", path="/")
    util.bitacora(db, Actor(kind="usuario", sub=sub, rol=cuenta.rol, cuenta_id=cuenta.id,
                            request_id=rid_de(request) or uuid.uuid4()),
                  "SESION_CREADA", entidad="cuentas", entidad_id=cuenta.id,
                  ip=request.client.host if request.client else None)
    db.commit()
    # Respuesta mínima: el frontend solo necesita el rol para pintar la vista
    # y la expiración para programar la renovación; los tokens NO salen.
    return {"rol": cuenta.rol, "expira_en": int(time.time()) + max_age}


def func_now():
    """Datetime actual en UTC (timezone-aware) para columnas TIMESTAMPTZ."""
    from datetime import datetime, timezone
    return datetime.now(timezone.utc)


@router.get("/sesion/actual")
async def sesion_actual(actor: Actor = Depends(usuario_actual), db: Session = Depends(get_db)):
    """Datos de la sesión vigente: sub, rol y titular asociado.

    El frontend la usa tras cargar para saber si el usuario es estudiante
    (tiene titular_id) o staff (NULL), y para refrescar el estado de la
    cuenta (activa/inactiva) en cada navegación.
    """
    c = db.query(Cuenta).filter(Cuenta.id == actor.cuenta_id).first()
    return {"sub": actor.sub, "rol": actor.rol, "titular_id": c.titular_id if c else None,
            "cuenta_activa": c.activa if c else False}


async def _canjear_refresh_token(refresh_token: str) -> dict:
    """Renueva los tokens en el IdP (grant_type=refresh_token, patrón BFF).

    A diferencia del canje de código, aquí el IdP puede devolver también un
    refresh_token nuevo (rotación del propio refresh): el caller decide si
    reescribe la cookie carne_rt con él.
    """
    data = {"grant_type": "refresh_token", "refresh_token": refresh_token}
    auth = None
    if settings.auth_client_auth_method.lower() == "basic":
        auth = (settings.auth_client_id, settings.auth_client_secret)
    else:
        data["client_id"] = settings.auth_client_id
        data["client_secret"] = settings.auth_client_secret
    async with httpx.AsyncClient(timeout=settings.integracion_timeout_ms / 1000,
                                 verify=trusted_ssl_context()) as cli:
        rid = request_ctx.request_id.get()
        r = await cli.post(f"{settings.identidad_api_url}/token",
                           data=data, auth=auth,
                           headers={"X-Request-Id": rid} if rid else {})
    if r.status_code != 200:
        # Refresh token inválido/revocado/expirado → la sesión terminó:
        # el frontend deberá volver al login (ERR_TOKEN_EXPIRADO).
        raise_err("ERR_TOKEN_EXPIRADO", "El IdP rechazó la renovación del token", 401)
    return r.json()


@router.post("/sesion/renovar")
async def renovar_sesion(request: Request, response: Response, db: Session = Depends(get_db)):
    """Compatibilidad opcional con proveedores que ofrecen refresh tokens.

    Campus no ofrece refresh y mantiene este flujo apagado. Al expirar la
    sesión, el usuario vuelve a iniciar sesión.

    La rotación del jti en Redis (``renovar_jti_vigente``) es atómica: si dos
    renovaciones corren a la vez con el mismo token, solo una gana — la otra
    recibe 401 y el cliente reintenta con el token nuevo.
    """
    if not settings.auth_refresh_enabled:
        raise_err("ERR_TOKEN_EXPIRADO", "La sesión expiró; inicia sesión de nuevo", 401)
    sid = request.cookies.get(settings.session_cookie_name, "").split(".")[0]
    rt = request.cookies.get("carne_rt")
    if not sid or not rt:
        raise_err("ERR_NO_AUTENTICADO", "Sin sesión que renovar")
    raw = session_store._r().get(f"{session_store.PREFIJO_SESION}{sid}")
    if not raw:
        raise_err("ERR_TOKEN_REVOCADO", "La sesión expiró o fue revocada", 401)
    import json as _j
    data = _j.loads(raw)

    if settings.identidad_api_url:
        # --- Camino real: refresh_token grant en el IdP ---
        tokens = await _canjear_refresh_token(rt)
        access = tokens.get("access_token", "")
        claims = pyjwt.decode(access, options={"verify_signature": False})
        sub = claims.get("sub") or data["sub"]
        # El token renovado debe ser del MISMO usuario: si el IdP devolvió
        # otro sub es una anomalía (token cruzado) → 401.
        if sub != data["sub"]:
            raise_err("ERR_TOKEN_INVALIDO", "El token renovado no corresponde a la sesión", 401)
        rol = (claims.get("rol") or claims.get("role") or data.get("rol", "")).upper()
        # Sin jti nuevo no se puede rotar: la sesión quedaría apuntando a un
        # token que no podemos invalidar después → se rechaza la renovación.
        nuevo_jti = claims.get("jti")
        if not nuevo_jti:
            raise_err("ERR_TOKEN_INVALIDO", "El IdP no emitió jti en el token renovado", 401)
        exp = int(claims.get("exp") or (time.time() + settings.auth_access_ttl_min * 60))
        # El IdP puede rotar también el refresh token; si viene, se reescribe
        # la cookie con el nuevo valor.
        nuevo_rt = tokens.get("refresh_token")
    else:
        # --- Camino STUB: se firma un access token de desarrollo ---
        nuevo_jti = str(uuid.uuid4())
        sub, rol, exp = data["sub"], data.get("rol", ""), \
            int(time.time()) + settings.auth_access_ttl_min * 60
        nuevo_rt = ""
        access = ""

    # Rotación atómica del jti: solo procede si la sesión aún apunta al jti
    # viejo (detecta renovaciones/cierres concurrentes).
    if not session_store.renovar_jti_vigente(sid, data["jti"], nuevo_jti,
                                           sub=sub, rol=rol or None):
        raise_err("ERR_TOKEN_REVOCADO", "La sesión expiró o fue revocada", 401)
    if not settings.identidad_api_url:
        # En STUB el access token no vino del IdP: se firma aquí con el jti
        # nuevo ya rotado en Redis.
        access = _dev_token(sub, rol, nuevo_jti, exp)
    if nuevo_rt:
        response.set_cookie("carne_rt", nuevo_rt,
                            max_age=settings.auth_refresh_ttl_hours * 3600,
                            **_cookie_flags())
    # El access_token SÍ sale al frontend en este endpoint (a diferencia del
    # login): la PWA lo guarda en memoria para las llamadas Bearer; nunca se
    # persiste en localStorage.
    return {"access_token": access, "expira_en": exp}


@router.post("/sesion/cierre")
async def cerrar_sesion(request: Request, response: Response,
                        body: CierreIn | None = Body(default=None),
                        db: Session = Depends(get_db)):
    """Revoca la sesión local; redirige solo si el proveedor ofrece logout.

    El navegador debe navegar a `idp_logout_url`: el IdP destruye su sesión
    SSO (RP-Initiated Logout) y redirige de vuelta a la app, donde el
    siguiente intento de login mostrará el formulario (no re-login silencioso).

    Campus no ofrece logout global: el token ID no se guarda y solo se revoca
    la sesión local en Redis.
    """
    sid = request.cookies.get(settings.session_cookie_name, "").split(".")[0]
    if sid:
        raw = session_store._r().get(f"{session_store.PREFIJO_SESION}{sid}")
        if raw:
            import json as _j
            data = _j.loads(raw)
            # Revoca la sesión en Redis: borra sesion:{sid} y marca el jti
            # como revocado para que un access token copiado no sirva.
            session_store.revocar_sesion(sid, data.get("jti", ""),
                                         settings.auth_access_ttl_min * 60)
    response.delete_cookie(settings.session_cookie_name, path="/")
    response.delete_cookie("carne_rt", path="/")
    # Un cierre también cancela cualquier intento OIDC abierto en otra
    # pestaña. La transacción Redis caduca sola, pero la cookie no debe
    # mezclar un callback viejo con el siguiente intento.
    response.delete_cookie("carne_oidc_tx", path="/api/v1/sesion")
    response.headers["Cache-Control"] = "no-store"
    # Si hay IdP configurado se construye la URL de logout RP-Initiated; sin
    # IdP (STUB puro) devuelve null y el frontend simplemente vuelve al login.
    idp_logout_url = None
    if settings.auth_logout_endpoint:
        params = {"client_id": settings.auth_client_id}
        if body and body.post_logout_redirect_uri:
            params["post_logout_redirect_uri"] = body.post_logout_redirect_uri
        idp_logout_url = f"{settings.auth_logout_endpoint}?{urlencode(params)}"
    return {"idp_logout_url": idp_logout_url}


@router.get("/salud")
async def salud(db: Session = Depends(get_db)):
    """Healthcheck ligero de la API: SELECT 1 contra la BD.

    Devuelve {"estado": "OK"|"DEGRADADO"} — lo usa el smoke test y el
    monitor para saber si el nodo puede atender (a diferencia de /health
    que también prueba Redis y devuelve 503 si algo falla).
    """
    try:
        db.execute(__import__("sqlalchemy").text("SELECT 1"))
        ok = True
    except Exception:
        ok = False
    return {"estado": "OK" if ok else "DEGRADADO"}
