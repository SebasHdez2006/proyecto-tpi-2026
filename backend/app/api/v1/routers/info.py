"""Endpoint de información del nodo: /api/v1/info.

Lo usa el smoke test y el balanceador para verificar que cada nodo app
responde y para identificarlo (node_id/hostname) — clave para demostrar la
distribución round-robin del despliegue (los hits rotan entre app1/app2/app3).
"""
import socket
from datetime import datetime, timezone

from fastapi import APIRouter

from app.core.config import settings

# Router de info: /api/v1/info, sin autenticación (datos no sensibles).
router = APIRouter(tags=["info"])


@router.get("/info")
def get_info():
    """Identidad y estado del nodo que respondió.

    Devuelve nombre de app, node_id configurado, hostname real del contenedor,
    modo de entorno, base de estáticos y timestamp UTC — suficiente para que
    un cliente verifique a qué nodo llegó su petición (prueba de balanceo).
    """
    return {
        "app": settings.app_name,
        "node_id": settings.node_id,
        "hostname": socket.gethostname(),
        "environment": settings.environment,
        "app_entorno": settings.app_entorno,
        "cdn_base_url": settings.vite_cdn_base_url,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
