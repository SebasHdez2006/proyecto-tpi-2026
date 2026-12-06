"""Utilidades transversales: bitácora de auditoría (RF-13) y QR firmado del carné (AJ-18).

``bitacora`` es la única vía para registrar eventos de auditoría — todo
router la llama antes del ``db.commit()`` para que el evento quede en la
misma transacción que la operación que describe (atómicamente: si la
operación falla, la bitácora tampoco se graba).

``qr_payload`` construye el contenido del QR impreso en el carné: los datos
del documento más una firma HMAC-SHA256 truncada, de modo que cualquiera
pueda verificar la autenticidad del QR sin consultar la base de datos.
"""
import hashlib
import hmac
import json
import uuid
from datetime import date

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.domain import BitacoraAuditoria


def bitacora(db: Session, actor, evento: str, resultado: str = "EXITO",
             entidad: str | None = None, entidad_id=None, detalle: dict | None = None,
             ip: str | None = None) -> None:
    """Registra un evento en bitacora_auditoria dentro de la transacción actual.

    Args:
        db: sesión SQLAlchemy del request (el commit lo hace el endpoint).
        actor: ``Actor`` de deps.py — de él salen cuenta_id o servicio_id y
            el request_id para correlación.
        evento: nombre del evento (CARNE_EMITIDO, CITA_CREADA, ...).
        resultado: EXITO | RECHAZO | ERROR (CA-13.1).
        entidad/entidad_id: tabla y objeto afectado (p. ej. 'carnes', 'AB12345').
        detalle: resumen JSONB del evento — NUNCA incluir secretos, tokens ni
            datos sensibles (RNF-10).
        ip: IP del cliente que originó la operación.

    Nota: no hace commit a propósito — se graba en el mismo commit que la
    operación auditada para que ambas sean atómicas.
    """
    db.add(BitacoraAuditoria(
        # El actor es XOR: usuario → cuenta_id, servicio → servicio_id.
        actor_cuenta_id=actor.cuenta_id if actor.kind == "usuario" else None,
        actor_servicio_id=actor.servicio_id if actor.kind == "servicio" else None,
        evento=evento, resultado=resultado,
        entidad=entidad, entidad_id=str(entidad_id) if entidad_id is not None else None,
        detalle=detalle, ip_origen=ip, request_id=actor.request_id,
    ))


def qr_payload(codigo: str, nombre: str, tipo: str, venc: date) -> str:
    """Contenido QR v1: datos + firma HMAC-SHA256 (AJ-18).

    Formato: ``{"v":1,"carne":..,"nombre":..,"tipo":..,"venc":..}|<firma>``
    donde la firma es los primeros 32 hex del HMAC-SHA256 del cuerpo JSON
    con ``carne_qr_hmac_secret``. La truncación a 128 bits es deliberada:
    suficiente para disuadir falsificación sin hacer el QR ilegible.
    Se guarda tal cual en ``carnes.datos_qr`` y se imprime en el carné.
    """
    cuerpo = {"v": 1, "carne": codigo, "nombre": nombre, "tipo": tipo,
              "venc": venc.isoformat()}
    # JSON compacto (sin espacios) y UTF-8: la firma debe reproducirse
    # idéntica al verificar, así que la serialización es determinista.
    crudo = json.dumps(cuerpo, separators=(",", ":"), ensure_ascii=False)
    firma = hmac.new(settings.carne_qr_hmac_secret.encode(), crudo.encode(),
                     hashlib.sha256).hexdigest()[:32]
    return f"{crudo}|{firma}"
