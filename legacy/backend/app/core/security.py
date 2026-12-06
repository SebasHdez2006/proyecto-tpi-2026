"""Dependencia de autenticación de servicios de la PoC — LEGACY.

`require_service_key` validaba un header `X-Service-Key` comparándolo en
texto plano con `settings.service_api_key`. Era el mecanismo de la Fase 0
para que "otros sistemas" consumieran la API.

Por qué es obsoleto (RN-21, ver legacy/README.md):
  * La credencial real va en `Authorization: Bearer <token>` y se valida
    contra el hash Argon2id almacenado en `clientes_servicio`
    (`backend/app/services/externals.py` + `core/deps.py`).
  * Nunca se compara el secreto en claro ni se guarda en la config.

Se conserva solo como referencia del enfoque original.
"""
from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyHeader

from app.core.config import settings

# Header que llevaba la clave de servicio en la PoC.
_service_key_header = APIKeyHeader(name="X-Service-Key", auto_error=False)


async def require_service_key(key: str | None = Depends(_service_key_header)) -> None:
    """Dependencia FastAPI: exige X-Service-Key == service_api_key (401 si no)."""
    if key != settings.service_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="service authentication required",
        )
