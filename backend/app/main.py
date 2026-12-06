import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.errors import ApiError, api_error_handler, error_body
from app.services import request_ctx
from app.services.redis_client import get_redis

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def _rate_limit_ok(request: Request) -> bool:
    """Ventana fija por IP: login más estricto que el resto (RNF-07, §3.4.1.1)."""
    ip = request.client.host if request.client else "desconocida"
    es_login = request.url.path.endswith("/sesion") and request.method == "POST"
    limite, ventana = (settings.rate_login_por_min, 60) if es_login \
        else (settings.rate_api_por_seg, 1)
    clave = f"rl:{'login' if es_login else 'api'}:{ip}"
    try:
        r = get_redis()
        n = r.incr(clave)
        if n == 1:
            r.expire(clave, ventana)
        return n <= limite
    except Exception:
        return True  # si Redis cae, no bloquear la operación


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    if not await _rate_limit_ok(request):
        err = ApiError("ERR_DEMASIADAS_PETICIONES", "Demasiadas peticiones", 429)
        return JSONResponse(status_code=429, content=error_body(request, err))
    return await call_next(request)


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    """request_id por petición + cabeceras de seguridad (RNF-07)."""
    rid = request.headers.get("x-request-id") or str(uuid.uuid4())
    request.state.request_id = rid
    request_ctx.request_id.set(rid)  # propagado a llamadas salientes (INT-*)
    try:
        response = await call_next(request)
    finally:
        request_ctx.request_id.set(None)  # no filtrar el id a la siguiente petición
    response.headers["X-Request-ID"] = rid
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Content-Security-Policy", "default-src 'self'")
    return response


@app.exception_handler(ApiError)
async def api_err(request: Request, exc: ApiError):
    return await api_error_handler(request, exc)


@app.exception_handler(StarletteHTTPException)
async def http_exc(request: Request, exc: StarletteHTTPException):
    mapping = {404: ("ERR_RECURSO_NO_ENCONTRADO", "Recurso no encontrado"),
               405: ("ERR_METODO_NO_PERMITIDO", "Método no permitido"),
               401: ("ERR_NO_AUTENTICADO", "No autenticado")}
    code, msg = mapping.get(exc.status_code, ("ERR_SOLICITUD_INVALIDA", str(exc.detail)))
    err = ApiError(code, msg, exc.status_code)
    return JSONResponse(status_code=exc.status_code, content=error_body(request, err))


@app.exception_handler(RequestValidationError)
async def valid_exc(request: Request, exc: RequestValidationError):
    err = ApiError("ERR_SOLICITUD_INVALIDA", "La solicitud no es válida", 400,
                   detalle=exc.errors())
    return JSONResponse(status_code=400, content=error_body(request, err))


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    err = ApiError("ERR_BD_NO_DISPONIBLE", "Error interno del servidor", 500)
    return JSONResponse(status_code=500, content=error_body(request, err))


app.include_router(api_router)
