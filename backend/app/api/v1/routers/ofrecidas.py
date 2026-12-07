"""Endpoints ofrecidas a clientes de servicio (INT-03, INT-05, INT-08).

Son las APIs que otros sistemas universitarios consumen con su api_key
(servicio_actual): Colecturía consulta la cuota mensual del estudiante
(INT-03), Proceso de grado los datos académicos para la carta (INT-05) y
Biblioteca la vigencia del carné (INT-08). Cada consulta queda en bitácora
con el servicio que la hizo (trazabilidad RN-21).
"""
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import Actor, servicio_actual
from app.core.errors import raise_err
from app.db.session import get_db
from app.models.domain import Carne, DatosAcademicos, Titular
from app.services import util

# Router de endpoints ofrecidos: autenticación por servicio (api_key).
router = APIRouter(tags=["ofrecidas"])


def _titular_o_404(db: Session, identificador: str) -> Titular:
    """Busca un titular por su identificador institucional o 404."""
    t = db.query(Titular).filter(Titular.identificador == identificador).first()
    if not t:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "Titular no encontrado", 404)
    return t


def _exigir_servicio(actor: Actor, *sistemas: str) -> None:
    """RN-21: cada endpoint ofrecido solo admite al/los cliente(s) de servicio
    que lo consumen — una credencial válida de OTRO sistema recibe 403, no
    datos (defensa en profundidad: la clave no es autorización total).
    """
    if not any(s in actor.servicio_nombre.upper() for s in sistemas):
        raise_err("ERR_ACCESO_DENEGADO",
                  f"Este servicio no tiene permiso sobre este endpoint ({actor.servicio_nombre})", 403)


@router.get("/estudiantes/{identificador}/cuota-mensual")
async def cuota_mensual(identificador: str, actor: Actor = Depends(servicio_actual),
                        db: Session = Depends(get_db)):
    """INT-03: monto de la cuota mensual del estudiante.

    La consume Colecturía para cobrar la mensualidad: devuelve el monto de
    ``datos_academicos.cuota_mensual`` junto a calidad y CUM por contexto.
    Exige que el titular tenga datos académicos (solo estudiantes los tienen).
    """
    _exigir_servicio(actor, "COLECTURIA")
    t = _titular_o_404(db, identificador)
    d = db.query(DatosAcademicos).filter(DatosAcademicos.titular_id == t.id).first()
    if not d:
        # Sin datos académicos no hay cuota que cobrar (docentes/empleados
        # no tienen fila en esta tabla — solo ESTUDIANTE, RN-02).
        raise_err("ERR_DATOS_ACADEMICOS_INCOMPLETOS", "Sin datos académicos", 422)
    # Bitácora del acceso del servicio: quién consultó qué titular (RN-21).
    util.bitacora(db, actor, "CUOTA_CONSULTADA", entidad="titulares", entidad_id=t.id,
                  detalle={"servicio": actor.servicio_nombre})
    db.commit()
    return {"identificador": identificador, "estado": t.estado,
            "cuota_mensual": float(d.cuota_mensual),
            "calidad": d.calidad, "cum": float(d.cum) if d.cum is not None else None}


@router.get("/estudiantes/{identificador}/datos-academicos")
async def datos_academicos(identificador: str, actor: Actor = Depends(servicio_actual),
                           db: Session = Depends(get_db)):
    """INT-05: calidad académica y CUM para la carta de egresado.

    La consume Proceso de grado para verificar que el estudiante cumple los
    requisitos de la carta (EGRESADO + CUM ≥ 7.0) antes de emitirla.
    """
    _exigir_servicio(actor, "PROCESO_GRADO")
    t = _titular_o_404(db, identificador)
    d = db.query(DatosAcademicos).filter(DatosAcademicos.titular_id == t.id).first()
    if not d:
        raise_err("ERR_DATOS_ACADEMICOS_INCOMPLETOS", "Sin datos académicos", 422)
    util.bitacora(db, actor, "DATOS_ACADEMICOS_CONSULTADOS", entidad="titulares", entidad_id=t.id,
                  detalle={"servicio": actor.servicio_nombre})
    db.commit()
    return {"identificador": identificador, "estado": t.estado, "calidad": d.calidad,
            "cum": float(d.cum) if d.cum is not None else None,
            "carrera_finalizada": d.carrera_finalizada}


@router.get("/carnes/{codigo}/vigencia")
async def vigencia_carne(codigo: str, actor: Actor = Depends(servicio_actual),
                         db: Session = Depends(get_db)):
    """INT-08: estado y vigencia de un carné por su código.

    La consume Biblioteca (y cualquier validador) para saber si un carné
    está vigente hoy: EMITIDO y fecha_vencimiento >= hoy. No requiere auth
    de usuario porque es una consulta de servicio, pero sí api_key válida
    del cliente correspondiente (RN-21).
    """
    _exigir_servicio(actor, "BIBLIOTECA")
    c = db.query(Carne).filter(Carne.codigo == codigo).first()
    if not c:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "Carné no encontrado", 404)
    t = db.query(Titular).filter(Titular.id == c.titular_id).first()
    util.bitacora(db, actor, "VIGENCIA_CONSULTADA", entidad="carnes", entidad_id=c.codigo,
                  detalle={"servicio": actor.servicio_nombre})
    db.commit()
    # La respuesta incluye lo que el validador necesita para cotejo: estado
    # del carné, del titular y si está vigente AHORA (EMITIDO + no vencido +
    # titular ACTIVO — un carné de un titular inactivo no sirve).
    vigente = (c.estado == "EMITIDO" and c.fecha_vencimiento is not None
               and c.fecha_vencimiento >= date.today()
               and t is not None and t.estado == "ACTIVO")
    return {"codigo": c.codigo, "estado": c.estado, "vigente": vigente,
            "existe": True,
            "estado_institucional": t.estado if t else None,
            "tipo_titular": t.tipo if t else None,
            "fecha_emision": c.fecha_emision.date().isoformat() if c.fecha_emision else None,
            "fecha_vencimiento": c.fecha_vencimiento.isoformat() if c.fecha_vencimiento else None}
