"""Formato de error único {error_code, mensaje, detalle, request_id, fecha} (§3.4.1.1)."""
import uuid
from datetime import datetime, timezone

from fastapi import Request
from fastapi.responses import JSONResponse


class ApiError(Exception):
    def __init__(self, error_code: str, mensaje: str, http: int = 400, detalle=None):
        self.error_code = error_code
        self.mensaje = mensaje
        self.http = http
        self.detalle = detalle
        super().__init__(mensaje)


def error_body(request: Request, err: ApiError) -> dict:
    return {
        "error_code": err.error_code,
        "mensaje": err.mensaje,
        "detalle": err.detalle,
        "request_id": getattr(request.state, "request_id", None) or str(uuid.uuid4()),
        "fecha": datetime.now(timezone.utc).isoformat(),
    }


async def api_error_handler(request: Request, exc: ApiError):
    return JSONResponse(status_code=exc.http, content=error_body(request, exc))


# Catálogo canónico (§3.4.1.1.2): error_code -> (http, mensaje base)
CATALOGO = {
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
    "ERR_FOTO_FORMATO_INVALIDO": (422, "Formato de foto no soportado"),
    "ERR_PRESENCIA_REQUERIDA": (422, "La confirmación presencial exige presente=true"),
    "ERR_FOTO_SIN_CONFIRMAR": (422, "Sin foto confirmada activa"),
    "ERR_DATOS_ACADEMICOS_INCOMPLETOS": (422, "Datos académicos incompletos"),
    "ERR_REQUISITOS_CARTA_NO_CUMPLIDOS": (422, "No cumple los requisitos para la carta"),
    "ERR_INSOLVENCIA_COLECTURIA": (422, "Deuda en Colecturía"),
    "ERR_MULTAS_BIBLIOTECA": (422, "Multas pendientes en Biblioteca"),
    "ERR_ADSCRIPCION_INVALIDA": (422, "Adscripción fuera del catálogo"),
    "ERR_FRANJA_NO_DISPONIBLE": (422, "La franja no está disponible"),
    "ERR_METODO_NO_PERMITIDO": (405, "Método no permitido"),
    "ERR_DEMASIADAS_PETICIONES": (429, "Demasiadas peticiones"),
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
    base_http, base_msg = CATALOGO.get(code, (400, code))
    raise ApiError(code, mensaje or base_msg, http or base_http, detalle)
