"""Endpoints ofrecidas a clientes de servicio (INT-03, INT-05, INT-08)."""
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import Actor, servicio_actual
from app.core.errors import raise_err
from app.db.session import get_db
from app.models.domain import Carne, DatosAcademicos, Titular
from app.services import util

router = APIRouter(tags=["ofrecidas"])


def _titular_o_404(db: Session, identificador: str) -> Titular:
    t = db.query(Titular).filter(Titular.identificador == identificador).first()
    if not t:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "Titular no encontrado", 404)
    return t


@router.get("/estudiantes/{identificador}/cuota-mensual")
async def cuota_mensual(identificador: str, actor: Actor = Depends(servicio_actual),
                        db: Session = Depends(get_db)):
    """INT-03: monto de la cuota mensual del estudiante."""
    t = _titular_o_404(db, identificador)
    d = db.query(DatosAcademicos).filter(DatosAcademicos.titular_id == t.id).first()
    if not d:
        raise_err("ERR_DATOS_ACADEMICOS_INCOMPLETOS", "Sin datos académicos", 422)
    util.bitacora(db, actor, "CUOTA_CONSULTADA", entidad="titulares", entidad_id=t.id,
                  detalle={"servicio": actor.servicio_nombre})
    db.commit()
    return {"identificador": identificador, "cuota_mensual": float(d.cuota_mensual),
            "calidad": d.calidad, "cum": float(d.cum) if d.cum is not None else None}


@router.get("/estudiantes/{identificador}/datos-academicos")
async def datos_academicos(identificador: str, actor: Actor = Depends(servicio_actual),
                           db: Session = Depends(get_db)):
    """INT-05: calidad académica y CUM para la carta de egresado."""
    t = _titular_o_404(db, identificador)
    d = db.query(DatosAcademicos).filter(DatosAcademicos.titular_id == t.id).first()
    if not d:
        raise_err("ERR_DATOS_ACADEMICOS_INCOMPLETOS", "Sin datos académicos", 422)
    util.bitacora(db, actor, "DATOS_ACADEMICOS_CONSULTADOS", entidad="titulares", entidad_id=t.id,
                  detalle={"servicio": actor.servicio_nombre})
    db.commit()
    return {"identificador": identificador, "calidad": d.calidad,
            "cum": float(d.cum) if d.cum is not None else None,
            "carrera_finalizada": d.carrera_finalizada}


@router.get("/carnes/{codigo}/vigencia")
async def vigencia_carne(codigo: str, actor: Actor = Depends(servicio_actual),
                         db: Session = Depends(get_db)):
    """INT-08: estado y vigencia de un carné por su código."""
    c = db.query(Carne).filter(Carne.codigo == codigo).first()
    if not c:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "Carné no encontrado", 404)
    util.bitacora(db, actor, "VIGENCIA_CONSULTADA", entidad="carnes", entidad_id=c.codigo,
                  detalle={"servicio": actor.servicio_nombre})
    db.commit()
    return {"codigo": c.codigo, "estado": c.estado,
            "fecha_emision": c.fecha_emision.date().isoformat() if c.fecha_emision else None,
            "fecha_vencimiento": c.fecha_vencimiento.isoformat() if c.fecha_vencimiento else None,
            "vigente": c.estado == "EMITIDO" and c.fecha_vencimiento is not None
                       and c.fecha_vencimiento >= date.today()}
