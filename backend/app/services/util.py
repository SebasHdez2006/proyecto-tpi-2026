"""Utilidades: bitácora de auditoría (RF-13) y QR firmado del carné (AJ-18)."""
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
    """Registra un evento; nunca incluye secretos ni tokens (RNF-10)."""
    db.add(BitacoraAuditoria(
        actor_cuenta_id=actor.cuenta_id if actor.kind == "usuario" else None,
        actor_servicio_id=actor.servicio_id if actor.kind == "servicio" else None,
        evento=evento, resultado=resultado,
        entidad=entidad, entidad_id=str(entidad_id) if entidad_id is not None else None,
        detalle=detalle, ip_origen=ip, request_id=actor.request_id,
    ))


def qr_payload(codigo: str, nombre: str, tipo: str, venc: date) -> str:
    """Contenido QR v1: datos + firma HMAC-SHA256 (AJ-18)."""
    cuerpo = {"v": 1, "carne": codigo, "nombre": nombre, "tipo": tipo,
              "venc": venc.isoformat()}
    crudo = json.dumps(cuerpo, separators=(",", ":"), ensure_ascii=False)
    firma = hmac.new(settings.carne_qr_hmac_secret.encode(), crudo.encode(),
                     hashlib.sha256).hexdigest()[:32]
    return f"{crudo}|{firma}"
