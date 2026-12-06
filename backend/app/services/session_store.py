"""Almacén de Sesiones en Redis: sesion:{sid} y revocado:{jti} (§3.2.6.2)."""
import json

from app.core.config import settings
from app.services.redis_client import get_redis

PREFIJO_SESION = "sesion:"
PREFIJO_REVOCADO = "revocado:"


def _r():
    return get_redis()


def crear_sesion(sid: str, sub: str, rol: str, jti: str, ttl: int | None = None,
                 id_token: str = "") -> None:
    data = {"sub": sub, "rol": rol, "jti": jti}
    if id_token:
        data["id_token"] = id_token  # para id_token_hint del logout OIDC (BFF: nunca sale al navegador)
    _r().set(f"{PREFIJO_SESION}{sid}", json.dumps(data),
             ex=ttl or settings.session_ttl_seconds)


def sesion_activa(sid: str, jti: str | None, sub: str) -> bool:
    """La sesión existe y el jti del access token sigue vigente."""
    raw = _r().get(f"{PREFIJO_SESION}{sid}")
    if not raw:
        return False
    data = json.loads(raw)
    if data.get("sub") != sub:
        return False
    if jti and jti != data.get("jti"):
        return False  # el access token fue rotado; el jti viejo ya no sirve
    return True


def actualizar_jti(sid: str, nuevo_jti: str) -> None:
    raw = _r().get(f"{PREFIJO_SESION}{sid}")
    if raw:
        data = json.loads(raw)
        data["jti"] = nuevo_jti
        ttl = _r().ttl(f"{PREFIJO_SESION}{sid}")
        _r().set(f"{PREFIJO_SESION}{sid}", json.dumps(data), ex=max(ttl, 60))


def revocar_sesion(sid: str, jti: str, ttl_restante: int) -> None:
    """Cierre de sesión: borra sesion:{sid} y marca revocado:{jti} (PNF-06)."""
    raw = _r().get(f"{PREFIJO_SESION}{sid}")
    if raw:
        _r().delete(f"{PREFIJO_SESION}{sid}")
        _r().set(f"{PREFIJO_REVOCADO}{jti}", "1", ex=max(ttl_restante, 60))


def jti_revocado(jti: str) -> bool:
    return bool(jti) and bool(_r().exists(f"{PREFIJO_REVOCADO}{jti}"))


def renovar_jti_vigente(sid: str, jti_viejo: str, jti_nuevo: str,
                        sub: str | None = None, rol: str | None = None) -> bool:
    """Renovación: el jti viejo queda revocado y el sid apunta al nuevo.
    Si el IdP rota sub/rol en el nuevo token, se actualizan en la sesión."""
    raw = _r().get(f"{PREFIJO_SESION}{sid}")
    if not raw:
        return False
    data = json.loads(raw)
    if data.get("jti") != jti_viejo:
        return False
    data["jti"] = jti_nuevo
    if sub:
        data["sub"] = sub
    if rol:
        data["rol"] = rol
    ttl = _r().ttl(f"{PREFIJO_SESION}{sid}")
    _r().set(f"{PREFIJO_SESION}{sid}", json.dumps(data), ex=max(ttl, 60))
    _r().set(f"{PREFIJO_REVOCADO}{jti_viejo}", "1", ex=settings.auth_access_ttl_min * 60 + 60)
    return True
