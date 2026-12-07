"""Formato de error único del proyecto (§3.4.1.1).

Toda respuesta de error de la API usa el mismo cuerpo JSON::

    {"error_code": "ERR_...", "mensaje": "...", "detalle": ...,
     "request_id": "...", "fecha": "..."}

``ApiError`` es la excepción de negocio que lanzan los routers y servicios;
los manejadores de ``main.py`` la traducen a ``JSONResponse`` con el código
HTTP correspondiente. ``CATALOGO`` fija el código canónico → (HTTP, mensaje)
para que el frontend (i18n) y los tests hablen siempre el mismo idioma de
errores.
"""
import uuid
from datetime import datetime, timezone

from fastapi import Request
from fastapi.responses import JSONResponse


class ApiError(Exception):
    """Error de negocio con código canónico, mensaje y detalle opcional.

    Atributos:
        error_code: código ERR_* del catálogo (§3.4.1.1.2).
        mensaje: texto en español que verá el usuario final.
        http: código HTTP de la respuesta (400 por defecto).
        detalle: información adicional estructurada (p. ej. errores de
            validación Pydantic); nunca debe contener secretos (RNF-10).
    """

    def __init__(self, error_code: str, mensaje: str, http: int = 400, detalle=None):
        self.error_code = error_code
        self.mensaje = mensaje
        self.http = http
        self.detalle = detalle
        # Exception.args queda con el mensaje para que tracebacks y logs
        # sigan siendo legibles.
        super().__init__(mensaje)


def error_body(request: Request, err: ApiError) -> dict:
    """Construye el cuerpo JSON único de error (§3.4.1.1).

    Incluye el ``request_id`` del middleware para correlación con los logs
    del nodo y con las llamadas salientes a sistemas externos; si por algún
    motivo no hay request (tests unitarios) genera un UUID nuevo.
    """
    return {
        "error_code": err.error_code,
        "mensaje": err.mensaje,
        "detalle": err.detalle,
        "request_id": getattr(request.state, "request_id", None) or str(uuid.uuid4()),
        "fecha": datetime.now(timezone.utc).isoformat(),
    }


async def api_error_handler(request: Request, exc: ApiError):
    """Manejador registrado en main.py para ApiError → JSONResponse."""
    return JSONResponse(status_code=exc.http, content=error_body(request, exc))


# Catálogo canónico (§3.4.1.1.2): error_code -> (http, mensaje base)
# Es la fuente de verdad de los códigos de error: raise_err() lo consulta
# para rellenar http/mensaje cuando el llamador no los da. Mantenerlo
# ordenado por código HTTP facilita auditar la semántica de cada error.
CATALOGO = {
    # --- 4xx: errores del cliente ---
    "ERR_SOLICITUD_INVALIDA": (400, "La solicitud no es válida"),
    "ERR_NO_AUTENTICADO": (401, "No autenticado"),
    "ERR_TOKEN_EXPIRADO": (401, "Token expirado"),
    "ERR_TOKEN_INVALIDO": (401, "Token inválido"),
    "ERR_TOKEN_REVOCADO": (401, "Token revocado"),
    "ERR_CREDENCIAL_SERVICIO_INVALIDA": (401, "Credencial de servicio inválida"),
    "ERR_ACCESO_DENEGADO": (403, "Acceso denegado"),
    "ERR_CAMPO_BLOQUEADO": (403, "Campo no editable por este rol"),
    "ERR_RECURSO_NO_ENCONTRADO": (404, "Recurso no encontrado"),
    "ERR_IDENTIFICADOR_DUPLICADO": (409, "Identificador ya registrado"),
    "ERR_TITULAR_INACTIVO": (409, "Titular inactivo"),
    "ERR_CARNE_YA_EMITIDO": (409, "El titular ya tiene un carné emitido"),
    "ERR_FOTO_VINCULADA": (409, "La foto está vinculada a un carné"),
    "ERR_CITA_DUPLICADA": (409, "El titular ya tiene una cita vigente"),
    "ERR_SIN_CUPO": (409, "La franja no tiene cupos disponibles"),
    # --- 422: la solicitud es válida pero viola una regla de negocio ---
    "ERR_FOTO_FORMATO_INVALIDO": (400, "Formato de foto no soportado"),
    "ERR_FOTO_TAMANO_EXCEDIDO": (400, "La foto supera el tamaño máximo"),
    "ERR_PRESENCIA_REQUERIDA": (422, "La confirmación presencial exige presente=true"),
    "ERR_FOTO_SIN_CONFIRMAR": (422, "Sin foto confirmada activa"),
    "ERR_DATOS_ACADEMICOS_INCOMPLETOS": (422, "Datos académicos incompletos"),
    "ERR_REQUISITOS_CARTA_NO_CUMPLIDOS": (422, "No cumple los requisitos para la carta"),
    "ERR_INSOLVENCIA_COLECTURIA": (422, "Deuda en Colecturía"),
    "ERR_MULTAS_BIBLIOTECA": (422, "Multas pendientes en Biblioteca"),
    "ERR_ADSCRIPCION_INVALIDA": (422, "Adscripción fuera del catálogo"),
    "ERR_FRANJA_NO_DISPONIBLE": (422, "La franja no está disponible"),
    # --- 405/429: método y tasa ---
    "ERR_METODO_NO_PERMITIDO": (405, "Método no permitido"),
    "ERR_DEMASIADAS_PETICIONES": (429, "Demasiadas peticiones"),
    # --- 503: dependencias externas caídas o configuración incompleta ---
    "ERR_BD_NO_DISPONIBLE": (503, "Base de datos no disponible"),
    "ERR_SESIONES_NO_DISPONIBLE": (503, "Almacén de sesiones no disponible"),
    "ERR_FOTOS_NO_DISPONIBLE": (503, "Almacén de fotos no disponible"),
    "ERR_COLECTURIA_NO_DISPONIBLE": (503, "Colecturía no disponible"),
    "ERR_BIBLIOTECA_NO_DISPONIBLE": (503, "Biblioteca no disponible"),
    "ERR_CATALOGOS_NO_DISPONIBLE": (503, "Catálogos no disponible"),
    "ERR_IDENTIDAD_NO_DISPONIBLE": (503, "Identidad no disponible"),
    "ERR_CONFIGURACION_INVALIDA": (503, "Configuración inválida"),
}


def raise_err(code: str, mensaje: str | None = None, http: int | None = None, detalle=None):
    """Lanza ``ApiError`` con los valores del catálogo como respaldo.

    Es la forma canónica de abortar un endpoint: el código ``ERR_*`` es
    obligatorio (lo usa el frontend para i18n); ``mensaje`` y ``http`` son
    opcionales porque el catálogo ya los define.

    Args:
        code: código canónico del catálogo.
        mensaje: mensaje específico que sobreescribe al del catálogo.
        http: código HTTP que sobreescribe al del catálogo.
        detalle: payload estructurado opcional para el cliente.

    Raises:
        ApiError: siempre — la función nunca retorna.
    """
    base_http, base_msg = CATALOGO.get(code, (400, code))
    raise ApiError(code, mensaje or base_msg, http or base_http, detalle)
