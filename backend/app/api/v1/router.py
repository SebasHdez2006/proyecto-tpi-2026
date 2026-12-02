from fastapi import APIRouter

from app.api.v1.routers import admin, documentos, health, info, ofrecidas, sesion, titulares

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router)
api_router.include_router(info.router)
api_router.include_router(sesion.router)
api_router.include_router(titulares.router)
api_router.include_router(documentos.router)
api_router.include_router(admin.router)
api_router.include_router(ofrecidas.router)
