"""Router agregado /api/v1: monta todos los routers de dominio.

Cada archivo en ``routers/`` define su propio ``APIRouter`` con sus endpoints;
aquí se incluyen bajo el prefijo común ``/api/v1`` para que main.py solo
necesite un ``include_router(api_router)``.
"""
from fastapi import APIRouter

from app.api.v1.routers import admin, documentos, health, info, ofrecidas, sesion, titulares

# Prefijo común de toda la API versionada (convención del proyecto).
api_router = APIRouter(prefix="/api/v1")

# Orden de inclusión: primero los de infraestructura (health/info, sin auth),
# luego sesión, luego los dominios de negocio (titulares/documentos/admin/
# ofrecidas). El orden no afecta el routing (FastAPI matchea por path), pero
# agrupa lógicamente: infra → auth → negocio → admin → servicios externos.
api_router.include_router(health.router)
api_router.include_router(info.router)
api_router.include_router(sesion.router)
api_router.include_router(titulares.router)
api_router.include_router(documentos.router)
api_router.include_router(admin.router)
api_router.include_router(ofrecidas.router)
