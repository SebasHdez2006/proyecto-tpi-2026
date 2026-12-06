"""Sesión (INT-09, CU-06): canje OIDC, consulta, renovación y cierre."""
import time
import uuid
from urllib.parse import urlencode

import httpx
import jwt as pyjwt
from fastapi import APIRouter, Body, Depends, Request, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import Actor, rid_de, usuario_actual
from app.core.errors import raise_err
from app.db.session import get_db
from app.models.domain import Cuenta, Titular
from app.services import request_ctx, session_store, util

router = APIRouter(tags=["sesion"])


class CanjeIn(BaseModel):
    code: str
    code_verifier: str
    redirect_uri: str = ""          # el mismo enviado al IdP en /authorize (Keycloak lo exige)


class CierreIn(BaseModel):
    post_logout_redirect_uri: str = ""   # a dónde vuelve el navegador tras el logout del IdP


def _cookie_flags() -> dict:
    return {"httponly": True, "secure": settings.app_env_mode == "INTERNET",
            "samesite": "strict", "path": "/"}


async def _canjear_en_idp(code: str, verifier: str, redirect_uri: str = "") -> dict:
    """Intercambia el código en el IdP con client_secret (AJ-20, BFF).

    En STUB (nunca en PRODUCCION) emite un token de desarrollo HS256 para que el
    flujo completo sea ejercitable sin IdP real.
    """
    if not settings.identidad_api_url:
        if settings.integracion_modo == "STUB" and settings.app_entorno != "PRODUCCION":
            sub = code.split("|")[0] or code
            jti = str(uuid.uuid4())
            exp = int(time.time()) + settings.auth_access_ttl_min * 60
            return {"access_token": _dev_token(sub, "", jti, exp),
                    "refresh_token": f"dev-rt-{uuid.uuid4()}"}
        raise_err("ERR_IDENTIDAD_NO_DISPONIBLE", "IdP no configurado", 503)
    async with httpx.AsyncClient(timeout=settings.integracion_timeout_ms / 1000) as cli:
        data = {"grant_type": "authorization_code", "code": code,
                "code_verifier": verifier, "client_id": settings.auth_client_id,
                "client_secret": settings.auth_client_secret}
        # Keycloak exige que coincida con el redirect_uri del /authorize; el
        # frontend lo envía (el IdP valida contra sus redirect URIs registradas).
        if redirect_uri or settings.auth_redirect_uri:
            data["redirect_uri"] = redirect_uri or settings.auth_redirect_uri
        rid = request_ctx.request_id.get()
        try:
            r = await cli.post(f"{settings.identidad_api_url}/token", data=data,
                               headers={"X-Request-Id": rid} if rid else {})
        except httpx.HTTPError:
            raise_err("ERR_IDENTIDAD_NO_DISPONIBLE", "El IdP no responde", 503)
    if r.status_code != 200:
        raise_err("ERR_NO_AUTENTICADO", "El IdP rechazó el canje del código", 401)
    return r.json()


def _dev_token(sub: str, rol: str, jti: str, exp: int) -> str:
    """Token HS256 de desarrollo cuando no hay JWKS configurado (solo DESARROLLO/PRUEBAS)."""
    return pyjwt.encode({"sub": sub, "rol": rol, "jti": jti, "aud": settings.auth_audience,
                         "iss": settings.auth_issuer, "exp": exp, "iat": int(time.time())},
                        settings.auth_client_secret or "dev-secret", algorithm="HS256")


@router.post("/sesion", status_code=201)
async def crear_sesion(body: CanjeIn, request: Request, response: Response, db: Session = Depends(get_db)):
    tokens = await _canjear_en_idp(body.code, body.code_verifier, body.redirect_uri)
    access = tokens.get("access_token", "")
    refresh = tokens.get("refresh_token", "")
    claims = pyjwt.decode(access, options={"verify_signature": False})
    sub = claims.get("sub")
    cuenta = db.query(Cuenta).filter(Cuenta.sub == sub, Cuenta.activa.is_(True)).first()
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
        raise_err("ERR_ACCESO_DENEGADO", "La cuenta no existe o está inactiva", 403)
    sid = str(uuid.uuid4())
    session_store.crear_sesion(sid, sub, cuenta.rol, claims.get("jti") or str(uuid.uuid4()),
                               id_token=tokens.get("id_token", ""))
    cuenta.ultimo_acceso_en = func_now()
    db.commit()
    max_age = settings.auth_refresh_ttl_hours * 3600
    response.set_cookie(settings.session_cookie_name, f"{sid}.f", max_age=max_age, **_cookie_flags())
    response.set_cookie("carne_rt", refresh, max_age=max_age, **_cookie_flags())
    util.bitacora(db, Actor(kind="usuario", sub=sub, rol=cuenta.rol, cuenta_id=cuenta.id,
                            request_id=rid_de(request) or uuid.uuid4()),
                  "SESION_CREADA", entidad="cuentas", entidad_id=cuenta.id,
                  ip=request.client.host if request.client else None)
    db.commit()
    return {"rol": cuenta.rol, "expira_en": int(time.time()) + settings.auth_access_ttl_min * 60}


def func_now():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc)


@router.get("/sesion/actual")
async def sesion_actual(actor: Actor = Depends(usuario_actual), db: Session = Depends(get_db)):
    c = db.query(Cuenta).filter(Cuenta.id == actor.cuenta_id).first()
    return {"sub": actor.sub, "rol": actor.rol, "titular_id": c.titular_id if c else None,
            "cuenta_activa": c.activa if c else False}


async def _canjear_refresh_token(refresh_token: str) -> dict:
    """Renueva los tokens en el IdP (grant_type=refresh_token, patrón BFF)."""
    async with httpx.AsyncClient(timeout=settings.integracion_timeout_ms / 1000) as cli:
        rid = request_ctx.request_id.get()
        r = await cli.post(f"{settings.identidad_api_url}/token",
                           data={"grant_type": "refresh_token",
                                 "refresh_token": refresh_token,
                                 "client_id": settings.auth_client_id,
                                 "client_secret": settings.auth_client_secret},
                           headers={"X-Request-Id": rid} if rid else {})
    if r.status_code != 200:
        raise_err("ERR_TOKEN_EXPIRADO", "El IdP rechazó la renovación del token", 401)
    return r.json()


@router.post("/sesion/renovar")
async def renovar_sesion(request: Request, response: Response, db: Session = Depends(get_db)):
    """Renueva el access token con el refresh cookie; rota jti en Redis.

    Con IdP real se canjea grant_type=refresh_token en el IdP (el access
    token nuevo trae el jti vigente); en STUB se firma uno de desarrollo.
    """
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
        tokens = await _canjear_refresh_token(rt)
        access = tokens.get("access_token", "")
        claims = pyjwt.decode(access, options={"verify_signature": False})
        sub = claims.get("sub") or data["sub"]
        if sub != data["sub"]:
            raise_err("ERR_TOKEN_INVALIDO", "El token renovado no corresponde a la sesión", 401)
        rol = (claims.get("rol") or claims.get("role") or data.get("rol", "")).upper()
        nuevo_jti = claims.get("jti")
        if not nuevo_jti:
            raise_err("ERR_TOKEN_INVALIDO", "El IdP no emitió jti en el token renovado", 401)
        exp = int(claims.get("exp") or (time.time() + settings.auth_access_ttl_min * 60))
        nuevo_rt = tokens.get("refresh_token")
    else:
        nuevo_jti = str(uuid.uuid4())
        sub, rol, exp = data["sub"], data.get("rol", ""), \
            int(time.time()) + settings.auth_access_ttl_min * 60
        nuevo_rt = ""
        access = ""

    if not session_store.renovar_jti_vigente(sid, data["jti"], nuevo_jti,
                                           sub=sub, rol=rol or None):
        raise_err("ERR_TOKEN_REVOCADO", "La sesión expiró o fue revocada", 401)
    if not settings.identidad_api_url:
        access = _dev_token(sub, rol, nuevo_jti, exp)
    if nuevo_rt:
        response.set_cookie("carne_rt", nuevo_rt,
                            max_age=settings.auth_refresh_ttl_hours * 3600,
                            **_cookie_flags())
    return {"access_token": access, "expira_en": exp}


@router.post("/sesion/cierre")
async def cerrar_sesion(request: Request, response: Response,
                        body: CierreIn | None = Body(default=None),
                        db: Session = Depends(get_db)):
    """Cierra la sesión de la app y devuelve la URL de logout del IdP (si hay).

    El navegador debe navegar a `idp_logout_url`: el IdP destruye su sesión
    SSO (RP-Initiated Logout) y redirige de vuelta a la app, donde el
    siguiente intento de login mostrará el formulario (no re-login silencioso).
    """
    sid = request.cookies.get(settings.session_cookie_name, "").split(".")[0]
    id_token = ""
    if sid:
        raw = session_store._r().get(f"{session_store.PREFIJO_SESION}{sid}")
        if raw:
            import json as _j
            data = _j.loads(raw)
            id_token = data.get("id_token", "")
            session_store.revocar_sesion(sid, data.get("jti", ""),
                                         settings.auth_access_ttl_min * 60)
    response.delete_cookie(settings.session_cookie_name, path="/")
    response.delete_cookie("carne_rt", path="/")
    idp_logout_url = None
    if settings.auth_issuer:
        params = {"client_id": settings.auth_client_id}
        if id_token:
            params["id_token_hint"] = id_token
        if body and body.post_logout_redirect_uri:
            params["post_logout_redirect_uri"] = body.post_logout_redirect_uri
        idp_logout_url = f"{settings.auth_issuer}/protocol/openid-connect/logout?{urlencode(params)}"
    return {"idp_logout_url": idp_logout_url}


@router.get("/salud")
async def salud(db: Session = Depends(get_db)):
    try:
        db.execute(__import__("sqlalchemy").text("SELECT 1"))
        ok = True
    except Exception:
        ok = False
    return {"estado": "OK" if ok else "DEGRADADO"}
