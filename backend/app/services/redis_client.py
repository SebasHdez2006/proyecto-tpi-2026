"""Cliente Redis singleton para sesiones, revocaciones y rate-limit.

Redis es el almacén central del sistema (prohibidas las sticky sessions):
los tres nodos app comparten el mismo ``redis_url``, así cualquier nodo
puede atender cualquier petición de una sesión y el rate-limit por IP es
realmente global (RNF-07).

El cliente se crea perezoso en el primer uso y se reutiliza: ``redis.Redis``
mantiene su propio pool de conexiones interno.
"""
import redis

from app.core.config import settings

# Singleton perezoso: None hasta la primera llamada a get_redis().
_client: redis.Redis | None = None


def get_redis() -> redis.Redis:
    """Devuelve el cliente Redis compartido, creándolo si es la primera vez.

    ``decode_responses=True`` hace que todos los valores vuelvan como ``str``
    (no bytes), que es lo que espera session_store y el rate-limit.

    Nota: la configuración TLS de REDIS_TLS/REDIS_CA_FILE se aplica en el
    cliente concreto donde haga falta; aquí basta la URL redis:// o
    rediss:// que arma el despliegue.
    """
    global _client
    if _client is None:
        _client = redis.Redis.from_url(settings.redis_url, decode_responses=True)
    return _client
