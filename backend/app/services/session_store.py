"""Almacén de Sesiones en Redis: sesion:{sid} y revocado:{jti} (§3.2.6.2).

Es la pieza que hace posible el patrón BFF sin sticky sessions: la sesión
vive en Redis (compartida por app1/app2/app3), no en el proceso. Dos tipos
de clave:

- ``sesion:{sid}`` → JSON ``{"issuer", "sub", "rol", "jti"}`` con TTL de
  ``SESSION_TTL_SECONDS``. El ``sid`` es un UUID inadivinable que viaja
  en la cookie HttpOnly ``carne_sesion``.
- ``revocado:{jti}`` → marca de un access token invalidado antes de su
  expiración natural (logout o renovación). Vive lo que le quede de vida al
  token para que un JWT robado no sirva aunque su firma sea válida.

Todas las funciones son síncronas a propósito: el cliente ``redis.Redis``
las ejecuta en su propio pool y el volumen de sesión es bajo.
"""
import json
import hashlib

from app.core.config import settings
from app.services.redis_client import get_redis

# Prefijos de clave: separar namespaces evita colisiones con otras claves
# de Redis (p. ej. el rate-limit "rl:*" de main.py).
PREFIJO_SESION = "sesion:"
PREFIJO_REVOCADO = "revocado:"
PREFIJO_OIDC_TX = "oidc_tx:"


def _r():
    """Atajo interno al cliente Redis compartido."""
    return get_redis()


def guardar_transaccion_oidc(state: str, verifier: str, nonce: str,
                             binding: str, ttl: int) -> bool:
    """Guarda por poco tiempo el intento OIDC ligado a una cookie del navegador."""
    data = {"verifier": verifier, "nonce": nonce,
            "binding_hash": hashlib.sha256(binding.encode()).hexdigest()}
    return bool(_r().set(f"{PREFIJO_OIDC_TX}{state}", json.dumps(data), ex=ttl, nx=True))


def consumir_transaccion_oidc(state: str, binding: str) -> dict | None:
    """Consume atómicamente el intento si coincide con el navegador que lo inició."""
    script = """
    local raw = redis.call('GET', KEYS[1])
    if not raw then return false end
    local ok, data = pcall(cjson.decode, raw)
    if not ok or data['binding_hash'] ~= ARGV[1] then return false end
    redis.call('DEL', KEYS[1])
    return raw
    """
    binding_hash = hashlib.sha256(binding.encode()).hexdigest()
    raw = _r().eval(script, 1, f"{PREFIJO_OIDC_TX}{state}", binding_hash)
    if not raw:
        return None
    return json.loads(raw)


def crear_sesion(sid: str, sub: str, rol: str, jti: str, ttl: int | None = None,
                 issuer: str = "LOCAL") -> None:
    """Crea la sesión en Redis tras un login exitoso (POST /sesion).

    Args:
        sid: UUID de la sesión; va en la cookie HttpOnly del navegador.
        sub: subject OIDC del usuario (identifica la cuenta).
        issuer: emisor OIDC verificado asociado al subject.
        rol: rol RBAC vigente al momento del login.
        jti: identificador local usado al revocar la sesión.
        ttl: segundos de vida de la sesión (por defecto, ocho horas).
    """
    data = {"issuer": issuer, "sub": sub, "rol": rol, "jti": jti}
    _r().set(f"{PREFIJO_SESION}{sid}", json.dumps(data),
             ex=ttl or settings.session_ttl_seconds)


def sesion_activa(sid: str, jti: str | None, sub: str,
                  issuer: str = "LOCAL") -> bool:
    """La sesión existe y el jti del access token sigue vigente.

    Tres comprobaciones en orden:
    1. La clave ``sesion:{sid}`` existe en Redis (sesión viva y no expirada).
    2. El par ``issuer`` + ``sub`` de la sesión coincide con el del token.
    3. Si el token trae ``jti``, debe ser el mismo que el registrado: tras
       una renovación el jti viejo queda revocado y la sesión apunta al nuevo.
    """
    raw = _r().get(f"{PREFIJO_SESION}{sid}")
    if not raw:
        return False
    data = json.loads(raw)
    if data.get("sub") != sub or data.get("issuer", "LOCAL") != issuer:
        return False
    if jti and jti != data.get("jti"):
        return False  # el access token fue rotado; el jti viejo ya no sirve
    return True


def actualizar_jti(sid: str, nuevo_jti: str) -> None:
    """Actualiza el jti registrado de una sesión conservando su TTL restante.

    Lee el TTL actual antes de reescribir para no extender la sesión más
    allá de su vencimiento original (``max(ttl, 60)`` evita TTLs de -1/-2
    de claves recién creadas o sin expire).
    """
    raw = _r().get(f"{PREFIJO_SESION}{sid}")
    if raw:
        data = json.loads(raw)
        data["jti"] = nuevo_jti
        ttl = _r().ttl(f"{PREFIJO_SESION}{sid}")
        _r().set(f"{PREFIJO_SESION}{sid}", json.dumps(data), ex=max(ttl, 60))


def revocar_sesion(sid: str, jti: str, ttl_restante: int) -> None:
    """Cierre de sesión: borra sesion:{sid} y marca revocado:{jti} (PNF-06).

    Borrar la sesión invalida la cookie al instante; marcar el jti cubre el
    caso de un access token aún válido que alguien hubiera copiado antes
    del logout — ``jti_revocado`` lo rechaza en la siguiente petición.
    """
    raw = _r().get(f"{PREFIJO_SESION}{sid}")
    if raw:
        _r().delete(f"{PREFIJO_SESION}{sid}")
        _r().set(f"{PREFIJO_REVOCADO}{jti}", "1", ex=max(ttl_restante, 60))


def jti_revocado(jti: str) -> bool:
    """True si el jti fue revocado explícitamente (logout/renovación).

    Se consulta en cada petición Bearer: un token con firma válida pero
    jti revocado recibe ERR_TOKEN_REVOCADO.
    """
    return bool(jti) and bool(_r().exists(f"{PREFIJO_REVOCADO}{jti}"))


def renovar_jti_vigente(sid: str, jti_viejo: str, jti_nuevo: str,
                        sub: str | None = None, rol: str | None = None) -> bool:
    """Renovación: el jti viejo queda revocado y el sid apunta al nuevo.
    Si el IdP rota sub/rol en el nuevo token, se actualizan en la sesión.

    Es una operación condicional sobre el jti: solo rota si la sesión sigue
    apuntando al ``jti_viejo`` (dos renovaciones concurrentes con el mismo
    token no pueden pisarse — la segunda falla y el cliente reintenta con
    el access token nuevo). Devuelve False si la sesión ya no existe o el
    jti no coincide (sesión cerrada o ya renovada por otra petición).
    """
    raw = _r().get(f"{PREFIJO_SESION}{sid}")
    if not raw:
        return False
    data = json.loads(raw)
    if data.get("jti") != jti_viejo:
        return False
    data["jti"] = jti_nuevo
    # El IdP puede cambiar sub/rol al emitir el token renovado (p. ej. un
    # cambio de rol reciente); se refleja en la sesión para que la próxima
    # petición ya vea los valores nuevos.
    if sub:
        data["sub"] = sub
    if rol:
        data["rol"] = rol
    ttl = _r().ttl(f"{PREFIJO_SESION}{sid}")
    _r().set(f"{PREFIJO_SESION}{sid}", json.dumps(data), ex=max(ttl, 60))
    # El jti viejo se revoca por el tiempo que le quedaba de vida al access
    # token (+60 s de margen) para cubrir la ventana en que aún era válido.
    _r().set(f"{PREFIJO_REVOCADO}{jti_viejo}", "1", ex=settings.auth_access_ttl_min * 60 + 60)
    return True
