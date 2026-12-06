"""Router de sesión de la PoC (Fase 0) — LEGACY, ya no se usa.

Implementaba un login mínimo: POST /session/login creaba una sesión en
Redis con un `username` libre (sin IdP, sin cuentas, sin roles) y un
contador `visits` que se incrementaba en cada GET /session. La cookie
`session_id` viajaba HttpOnly.

Por qué es obsoleto (ver legacy/README.md):
  * La identidad real es OIDC (INT-04/INT-09): el `sub` lo emite el IdP y
    la sesión la crea `app/api/v1/routers/sesion.py` tras el canje del
    `code` + `code_verifier` (PKCE), con cookies `carne_sesion`/`carne_rt`
    y revocación por `jti` en `revocado:`.
  * Este router guardaba `session:{sid}` con datos en claro y sin actor;
    la sesión real es `sesion:{sid}` con sub/rol/jti.
  * Ya no está incluido en `app/api/v1/router.py` del backend actual.

Se conserva solo como referencia del enfoque original antes del rediseño.
"""
import json
import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Request, Response, status
from pydantic import BaseModel

from app.core.config import settings
from app.services.redis_client import get_redis

# Prefijo /session (singular) — distinto del /sesion del backend real.
router = APIRouter(prefix="/session", tags=["session"])


class LoginRequest(BaseModel):
    """Body del login PoC: solo un username libre, sin password ni IdP."""
    username: str


def _key(session_id: str) -> str:
    """Clave Redis de la sesión PoC: `session:{sid}` (prefijo distinto al real)."""
    return f"session:{session_id}"


def _load(session_id: str) -> dict:
    """Lee la sesión de Redis; 401 si no existe o expiró (TTL)."""
    raw = get_redis().get(_key(session_id))
    if raw is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid session")
    return json.loads(raw)


def _save(session_id: str, data: dict) -> None:
    """Persiste la sesión con el TTL configurado (session_ttl_seconds)."""
    get_redis().set(_key(session_id), json.dumps(data), ex=settings.session_ttl_seconds)


@router.post("/login", status_code=status.HTTP_201_CREATED)
def login(body: LoginRequest, response: Response):
    """Login PoC: crea sesión en Redis y devuelve cookie HttpOnly.

    No verifica credenciales (acepta cualquier username) — era solo para
    demostrar la rotación de nodos del balanceador con una sesión compartida.
    """
    session_id = secrets.token_urlsafe(32)
    data = {
        "username": body.username,
        "visits": 0,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "created_on_node": settings.node_id,
    }
    _save(session_id, data)
    response.set_cookie(
        settings.session_cookie_name,
        session_id,
        max_age=settings.session_ttl_seconds,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
        path="/",
    )
    return {"session": data, "served_by": settings.node_id}


@router.get("")
def get_session(request: Request):
    """Lee la sesión de la cookie, incrementa `visits` y anota el nodo que
    respondió — la prueba de que la sesión sobrevive a la rotación del LB."""
    session_id = request.cookies.get(settings.session_cookie_name)
    if not session_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="no session cookie")
    data = _load(session_id)
    data["visits"] += 1
    data["last_node"] = settings.node_id
    _save(session_id, data)
    return {"session": data, "served_by": settings.node_id}


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response):
    """Cierra sesión: borra la clave de Redis y la cookie."""
    session_id = request.cookies.get(settings.session_cookie_name)
    if session_id:
        get_redis().delete(_key(session_id))
    response.delete_cookie(settings.session_cookie_name, path="/")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
