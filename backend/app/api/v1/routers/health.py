"""Healthcheck de infraestructura: Redis + PostgreSQL.

A diferencia de ``/salud`` (que solo prueba la BD y devuelve JSON), este
endpoint devuelve 503 si ALGUNA dependencia falla — lo usan el balanceador
y Docker para decidir si el nodo sigue recibiendo tráfico (healthcheck real
de disponibilidad, no solo "la app responde").
"""
from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.db.session import engine
from app.services.redis_client import get_redis

# Router de infraestructura: /api/v1/health, sin autenticación.
router = APIRouter(tags=["health"])


@router.get("/health")
def health():
    """Prueba las dos dependencias duras: Redis (sesiones/rate-limit) y Postgres.

    Devuelve 200 {"status":"ok"} solo si ambas responden; si alguna falla
    devuelve 503 {"status":"degraded","checks":{...}} con el detalle por
    dependencia para que el operador sepa cuál cayó.
    """
    checks: dict[str, str] = {}
    try:
        # PING es la operación más barata de Redis: verifica que el servidor
        # responde, no solo que el socket está abierto.
        get_redis().ping()
        checks["redis"] = "ok"
    except Exception:
        checks["redis"] = "fail"
    try:
        # SELECT 1 contra el engine: verifica que hay una conexión viva en el
        # pool y que Postgres acepta queries (no solo el handshake TCP).
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception:
        checks["database"] = "fail"

    ok = all(v == "ok" for v in checks.values())
    return JSONResponse(
        status_code=status.HTTP_200_OK if ok else status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"status": "ok" if ok else "degraded", "checks": checks},
    )
