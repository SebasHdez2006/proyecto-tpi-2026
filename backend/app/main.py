"""Punto de entrada de la aplicación FastAPI (carne-api).

Responsabilidades de este módulo:

- Instanciar la app con la documentación OpenAPI en ``/api/docs``
  (requisito del proyecto: APIs REST programadas a mano, §3.4.1).
- Montar el middleware en orden: CORS, límite de tasa por IP y
  ``request_id`` + cabeceras de seguridad (RNF-07).
- Registrar los manejadores de error que traducen ``ApiError`` y las
  excepciones de Starlette/Pydantic al formato único de error del
  proyecto ``{error_code, mensaje, detalle, request_id, fecha}``
  (§3.4.1.1).
- Montar el router agregado ``/api/v1`` con todos los endpoints.

El mismo código sirve para internet e intranet: toda diferencia va en
``.env`` (``APP_ENV_MODE``, ``INTEGRACION_MODO``) y overrides de compose
(RESTR-09).
"""
import asyncio
import logging
import time
import uuid

import redis as redis_lib
import httpx
from fastapi import FastAPI, Request
from sqlalchemy.exc import OperationalError as SAOperationalError
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.errors import ApiError, api_error_handler, error_body
from app.core.tls import trusted_ssl_context
from app.db.session import SessionLocal
from app.models.domain import ConsumoApi
from app.services import request_ctx
from app.services.redis_client import get_redis

# Instancia principal de FastAPI. ``docs_url``/``openapi_url`` bajo /api
# siguen la convención del proyecto (la doc interactiva vive en /api/docs).
app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)


@app.on_event("startup")
async def crear_cliente_http_oidc() -> None:
    """Mantiene un pool TLS por nodo para reutilizar conexiones con el IdP."""
    if settings.identidad_api_url:
        app.state.oidc_http_client = httpx.AsyncClient(
            timeout=settings.integracion_timeout_ms / 1000,
            verify=trusted_ssl_context(),
            limits=httpx.Limits(
                max_connections=20,
                max_keepalive_connections=10,
                keepalive_expiry=60.0,
            ),
        )


@app.on_event("shutdown")
async def cerrar_cliente_http_oidc() -> None:
    """Cierra el pool TLS del IdP al detener el nodo."""
    client = getattr(app.state, "oidc_http_client", None)
    if client is not None:
        await client.aclose()


def integraciones_sin_configurar() -> list[str]:
    """Variables de integración vacías con INTEGRACION_MODO=REAL: cada una es un
    503 en su endpoint. El bloqueo previo lo hace `ops readiness`; esto solo
    deja constancia en el log del nodo."""
    # STUB nunca exige credenciales externas: solo tiene sentido auditar la
    # configuración cuando el modo es REAL (producción real, sin simuladores).
    if settings.integracion_modo.upper() != "REAL":
        return []
    # Variables por sistema externo consumido (INT-01 Colecturía, INT-02
    # Biblioteca, INT-06 Identidad/cuentas, INT-07 Catálogos): URL base +
    # token de servicio para cada uno.
    requeridas = ("identidad_cuentas_api_url", "identidad_api_token", "catalogos_api_url",
                  "catalogos_api_token", "colecturia_api_url", "colecturia_api_token",
                  "biblioteca_api_url", "biblioteca_api_token")
    # Se devuelven en MAYÚSCULAS porque es como se nombran en el .env y en
    # los mensajes de `ops readiness`, para que el log sea directamente
    # accionable por el operador.
    return [v.upper() for v in requeridas if not getattr(settings, v)]


@app.on_event("startup")
async def avisar_readiness() -> None:
    """Hook de arranque: deja en el log del nodo qué integraciones REAL
    arrancaron sin configurar (responderán 503 en runtime).

    No aborta el inicio a propósito: el healthcheck y `ops readiness` son
    quienes deciden si el nodo entra al pool del balanceador.
    """
    faltan = integraciones_sin_configurar()
    if faltan:
        # Se loguea en el logger de uvicorn para que la línea aparezca en la
        # salida estándar del contanque junto al resto de eventos del servidor.
        logging.getLogger("uvicorn.error").warning(
            "INTEGRACION_MODO=REAL con variables vacías (responderán 503): %s", ", ".join(faltan))

# CORS: el navegador del PWA habla con la API del mismo origen en producción,
# pero en desarrollo el Vite (localhost:5173) es otro origen. La lista sale de
# CORS_ALLOWED_ORIGINS (coma-separada) para no hardcodear dominios.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,   # necesario para que el navegador envíe las cookies de sesión
    allow_methods=["*"],
    allow_headers=["*"],
)


async def _rate_limit_ok(request: Request) -> bool:
    """Ventana fija por IP: login más estricto que el resto (RNF-07, §3.4.1.1)."""
    # Clave de limitación: IP del cliente tal como la ve el proxy (en Docker
    # el nginx termina TLS y reenvía; si no hay client se usa 'desconocida').
    ip = request.client.host if request.client else "desconocida"
    # El POST /sesion (canje OIDC) es el endpoint más sensible a fuerza bruta,
    # por eso tiene ventana de 60 s y cupo menor que el resto de la API.
    es_login = request.method == "POST" and (
        request.url.path.endswith("/sesion")
        or request.url.path.endswith("/sesion/oidc/inicio")
    )
    limite, ventana = (settings.rate_login_por_min, 60) if es_login \
        else (settings.rate_api_por_seg, 1)
    # Contador en Redis compartido entre app1/app2/app3: sin él cada nodo
    # llevaría su propia ventana y el límite real sería x3 (RNF-07).
    clave = f"rl:{'login' if es_login else 'api'}:{ip}"
    try:
        r = get_redis()
        n = r.incr(clave)
        # La primera petición de la ventana fija el TTL; las siguientes solo
        # incrementan el contador hasta que la clave expire.
        if n == 1:
            r.expire(clave, ventana)
        return n <= limite
    except Exception:
        # Fail-open deliberado: si Redis cae, preferimos servir la petición a
        # dejar la API inutilizable (la disponibilidad prima sobre el límite).
        return True  # si Redis cae, no bloquear la operación


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    """Middleware de límite de tasa: responde 429 con el formato de error
    único cuando la ventana por IP se excede (RNF-07)."""
    if not await _rate_limit_ok(request):
        err = ApiError("ERR_DEMASIADAS_PETICIONES", "Demasiadas peticiones", 429)
        return JSONResponse(status_code=429, content=error_body(request, err))
    return await call_next(request)


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    """request_id por petición + cabeceras de seguridad (RNF-07).

    - Propaga el ``X-Request-Id`` entrante (o genera uno UUID) para correlación
      extremo a extremo con los sistemas externos (INT-*).
    - Lo guarda en ``request.state`` (lo leen los manejadores de error) y en
      un ContextVar (lo leen los clientes salientes de ``externals.py``).
    - Añade las cabeceras de seguridad HTTP a toda respuesta.
    """
    # Se respeta el X-Request-Id que mande el cliente (p. ej. el balanceador
    # o el propio frontend) para no romper trazas ya iniciadas aguas arriba.
    rid = request.headers.get("x-request-id") or str(uuid.uuid4())
    request.state.request_id = rid
    request_ctx.request_id.set(rid)  # propagado a llamadas salientes (INT-*)
    try:
        response = await call_next(request)
    finally:
        # El ContextVar se limpia siempre: en un worker reutilizado, un id
        # residual contaminaría la correlación de la siguiente petición.
        request_ctx.request_id.set(None)  # no filtrar el id a la siguiente petición
    response.headers["X-Request-ID"] = rid
    # Cabeceras duras de seguridad (setdefault por si un endpoint ya fijó una):
    # nosniff evita MIME-sniffing, DENY bloquea iframes (clickjacking),
    # Referrer-Policy limita fuga de URLs y CSP restringe orígenes a 'self'.
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("Content-Security-Policy", "default-src 'self'")
    return response


# Rutas excluidas de consumo_api: son healthchecks de infraestructura que
# golpean docker/nginx cada pocos segundos — su volumen taparía el consumo
# real de los equipos en el monitor.
_CONSUMO_SKIP = {"/api/v1/health", "/api/v1/salud"}


def _ruta_plantilla(request: Request) -> str:
    """Plantilla de la ruta (``/api/v1/titulares/{id}``) en vez de la URL con ids.

    Prefiere ``scope["route"]`` si el router lo expone; si no, busca la ruta
    registrada de ``app.routes`` cuyo endpoint coincide con
    ``scope["endpoint"]``. Como último recurso devuelve el path crudo —
    menos agrupable, pero siempre informativo.
    """
    path = getattr(request.scope.get("route"), "path", None)
    if path:
        return path
    endpoint = request.scope.get("endpoint")
    if endpoint is not None:
        for r in app.routes:
            if getattr(r, "endpoint", None) is endpoint:
                return r.path
    return request.url.path


def _registrar_consumo(datos: dict) -> None:
    """INSERT best-effort en ``consumo_api``; nunca propaga errores.

    Corre en un threadpool (``run_in_threadpool``): la sesión de SQLAlchemy
    es síncrona y no debe bloquear el event loop. Si la tabla aún no existe
    (migración pendiente) o Postgres falla, solo queda una línea en el log
    del nodo — la observabilidad no puede tirar abajo la API.
    """
    try:
        with SessionLocal() as db:
            db.add(ConsumoApi(**datos))
            db.commit()
    except Exception:
        logging.getLogger("uvicorn.error").warning(
            "consumo_api: no se pudo registrar la petición", exc_info=True)


def _consumo_log(request: Request, status: int, inicio: float) -> None:
    """Arma la fila de consumo y dispara el INSERT en segundo plano."""
    if not settings.consumo_api_log or request.url.path in _CONSUMO_SKIP:
        return
    rid = getattr(request.state, "request_id", None)
    try:
        rid = uuid.UUID(str(rid)) if rid else None
    except (ValueError, AttributeError, TypeError):
        rid = None
    datos = {
        "node_id": settings.node_id,
        "metodo": request.method,
        "ruta": _ruta_plantilla(request),
        "status": status,
        "duracion_ms": int((time.perf_counter() - inicio) * 1000),
        "ip_origen": request.client.host if request.client else None,
        "user_agent": (request.headers.get("user-agent") or "")[:300] or None,
        "request_id": rid,
    }
    # Fire-and-forget: NO se espera el INSERT. La respuesta sale ya y la
    # escritura ocurre en segundo plano — si Postgres está lento o caído,
    # la API no se degrada por la observabilidad. _registrar_consumo ya
    # captura sus errores; el callback evita el warning de "exception was
    # never retrieved" si algo escapara antes de entrar a su try.
    task = asyncio.create_task(run_in_threadpool(_registrar_consumo, datos))
    task.add_done_callback(
        lambda t: None if t.cancelled() else t.exception())


@app.middleware("http")
async def consumo_middleware(request: Request, call_next):
    """Observabilidad de consumo: una fila en ``consumo_api`` por petición.

    Se define el último a propósito: es el middleware más externo, así que
    registra también las peticiones que el rate-limit rechaza con 429 —
    justo el tráfico abusivo que interesa vigilar. La escritura es
    best-effort y en threadpool: no añade latencia perceptible ni puede
    romper la respuesta.
    """
    if not settings.consumo_api_log or request.url.path in _CONSUMO_SKIP:
        return await call_next(request)
    inicio = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        _consumo_log(request, 500, inicio)
        raise
    _consumo_log(request, response.status_code, inicio)
    return response


@app.exception_handler(ApiError)
async def api_err(request: Request, exc: ApiError):
    """Traduce ``ApiError`` (los errores de negocio del proyecto) al formato
    único de respuesta de error (§3.4.1.1)."""
    return await api_error_handler(request, exc)


@app.exception_handler(StarletteHTTPException)
async def http_exc(request: Request, exc: StarletteHTTPException):
    """Normaliza las HTTPException de Starlette/FastAPI (404, 405, 401...)
    al catálogo de códigos del proyecto para que el frontend siempre reciba
    ``error_code`` + ``mensaje`` en español."""
    # Los códigos de estado más frecuentes se mapean a sus ERR_* canónicos;
    # cualquier otro cae al genérico ERR_SOLICITUD_INVALIDA con el detalle
    # original de Starlette.
    mapping = {404: ("ERR_RECURSO_NO_ENCONTRADO", "Recurso no encontrado"),
               405: ("ERR_METODO_NO_PERMITIDO", "Método no permitido"),
               401: ("ERR_NO_AUTENTICADO", "No autenticado")}
    code, msg = mapping.get(exc.status_code, ("ERR_SOLICITUD_INVALIDA", str(exc.detail)))
    err = ApiError(code, msg, exc.status_code)
    return JSONResponse(status_code=exc.status_code, content=error_body(request, err))


@app.exception_handler(RequestValidationError)
async def valid_exc(request: Request, exc: RequestValidationError):
    """Errores de validación Pydantic (body/params que no cumplen el esquema)
    → 400 con el detalle de campos inválidos para depuración del cliente."""
    # exc.errors() puede traer en ctx objetos no serializables (p. ej. la
    # excepción original de un value_error de Pydantic) → se recorta a los
    # campos estables para que JSONResponse no reviente con un 500.
    detalle = [{"loc": list(e.get("loc", ())), "msg": e.get("msg"),
                "type": e.get("type")} for e in exc.errors()]
    err = ApiError("ERR_SOLICITUD_INVALIDA", "La solicitud no es válida", 400,
                   detalle=detalle)
    return JSONResponse(status_code=400, content=error_body(request, err))


@app.exception_handler(SAOperationalError)
async def db_down(request: Request, exc: SAOperationalError):
    """EF-03: la base de datos no responde (conexión rechazada, pool agotado,
    BD caída) → 503 ERR_BD_NO_DISPONIBLE, nunca un 500 con traceback ni una
    escritura confirmada a medias (la transacción aborta sola)."""
    err = ApiError("ERR_BD_NO_DISPONIBLE", "La base de datos no está disponible", 503)
    return JSONResponse(status_code=503, content=error_body(request, err))


@app.exception_handler(redis_lib.RedisError)
async def redis_down(request: Request, exc: redis_lib.RedisError):
    """EF-11: el almacén de sesiones no responde → 503
    ERR_SESIONES_NO_DISPONIBLE (falla cerrada: ninguna acción protegida se
    autoriza sin validar la sesión en Redis)."""
    err = ApiError("ERR_SESIONES_NO_DISPONIBLE", "El almacén de sesiones no está disponible", 503)
    return JSONResponse(status_code=503, content=error_body(request, err))


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    """Red de seguridad: cualquier excepción no prevista responde 500 con el
    formato único. El detalle interno NO se expone al cliente (RNF-10); queda
    en el log del servidor para el operador."""
    err = ApiError("ERR_BD_NO_DISPONIBLE", "Error interno del servidor", 500)
    return JSONResponse(status_code=500, content=error_body(request, err))


# Monta /api/v1 con todos los routers (health, info, sesion, titulares,
# documentos, admin, ofrecidas) — ver api/v1/router.py.
app.include_router(api_router)
