"""Titulares (INT-10), expediente propio (INT-14) y citas (INT-16)."""
import re
import secrets
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import Actor, usuario_actual, exigir_staff, titular_del_actor
from app.core.errors import ApiError, raise_err
from app.db.session import get_db
from app.models.domain import (CartaEgresado, Carne, CitaFoto, Cuenta,
                               DatosAcademicos, Fotografia, FranjaAtencion,
                               Titular)
from app.services import externals, util

router = APIRouter(tags=["titulares"])

TIPOS = {"ESTUDIANTE", "DOCENTE", "EMPLEADO"}
TIPOS_CARTA = {"NUEVO_INGRESO", "CONTRATACION"}
CAMPOS_BLOQUEADOS_USUARIO = {"identificador", "tipo", "estado", "facultad_codigo",
                             "escuela_codigo", "carrera_codigo", "tipo_carta", "carta_referencia"}


class TitularIn(BaseModel):
    identificador: str = Field(min_length=1, max_length=20)
    tipo: str
    nombre_completo: str = Field(min_length=3, max_length=150)
    fecha_nacimiento: date | None = None
    telefono: str | None = Field(None, max_length=30)
    correo: str | None = Field(None, max_length=150)
    direccion: str | None = Field(None, max_length=200)
    facultad_codigo: str = Field(min_length=1, max_length=20)
    escuela_codigo: str | None = Field(None, min_length=1, max_length=20)
    carrera_codigo: str | None = Field(None, min_length=1, max_length=20)
    tipo_carta: str
    carta_referencia: str = Field(min_length=1, max_length=50)


class TitularPatch(BaseModel):
    nombre_completo: str | None = Field(None, min_length=3, max_length=150)
    fecha_nacimiento: date | None = None
    telefono: str | None = Field(None, max_length=30)
    correo: str | None = Field(None, max_length=150)
    direccion: str | None = Field(None, max_length=200)
    facultad_codigo: str | None = Field(None, min_length=1, max_length=20)
    escuela_codigo: str | None = Field(None, min_length=1, max_length=20)
    carrera_codigo: str | None = Field(None, min_length=1, max_length=20)
    tipo_carta: str | None = None
    carta_referencia: str | None = Field(None, max_length=50)


class ContactoPatch(BaseModel):
    telefono: str | None = Field(None, max_length=30)
    correo: str | None = Field(None, max_length=150)
    direccion: str | None = Field(None, max_length=200)


def _titular_json(t: Titular) -> dict:
    return {"id": t.id, "identificador": t.identificador, "tipo": t.tipo, "estado": t.estado,
            "nombre_completo": t.nombre_completo,
            "fecha_nacimiento": t.fecha_nacimiento.isoformat() if t.fecha_nacimiento else None,
            "telefono": t.telefono, "correo": t.correo, "direccion": t.direccion,
            "facultad_codigo": t.facultad_codigo, "escuela_codigo": t.escuela_codigo,
            "carrera_codigo": t.carrera_codigo, "tipo_carta": t.tipo_carta,
            "carta_referencia": t.carta_referencia}


def _get_titular(db: Session, tid: int) -> Titular:
    t = db.query(Titular).filter(Titular.id == tid).first()
    if not t:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "Titular no encontrado", 404)
    return t


async def _validar_adscripcion(fac: str, esc: str | None, car: str | None) -> None:
    if not await externals.validar_adscripcion(fac, esc, car):
        raise_err("ERR_ADSCRIPCION_INVALIDA", "La adscripción no existe en el catálogo", 422)


def _validar_reglas_titular(tipo: str, tipo_carta: str | None, facultad: str | None,
                            escuela: str | None, carrera: str | None) -> None:
    """Espejo de ck_titular_adscripcion + ck_titular_tipo_carta (RN-03/RN-04):
    responder 422 controlado en vez de un IntegrityError 500 de Postgres."""
    if not facultad:
        raise_err("ERR_SOLICITUD_INVALIDA", "facultad_codigo es obligatorio", 400)
    esperado = "NUEVO_INGRESO" if tipo == "ESTUDIANTE" else "CONTRATACION"
    if tipo_carta is not None:
        if tipo_carta not in TIPOS_CARTA:
            raise_err("ERR_SOLICITUD_INVALIDA",
                      f"tipo_carta debe ser una de {sorted(TIPOS_CARTA)}", 400)
        if tipo_carta != esperado:
            raise_err("ERR_SOLICITUD_INVALIDA",
                      f"tipo_carta para {tipo} debe ser {esperado}", 400)
    if tipo == "ESTUDIANTE" and not (escuela or carrera):
        raise_err("ERR_SOLICITUD_INVALIDA",
                  "Un ESTUDIANTE requiere escuela_codigo o carrera_codigo", 400)
    if tipo in ("DOCENTE", "EMPLEADO") and not escuela:
        raise_err("ERR_SOLICITUD_INVALIDA",
                  f"Un {tipo} requiere escuela_codigo", 400)


@router.post("/titulares", status_code=201)
async def crear_titular(body: TitularIn, request: Request, actor: Actor = Depends(exigir_staff),
                        db: Session = Depends(get_db)):
    """Alta de titular (CU-07): valida adscripción en INT-07, inserta titular +
    datos académicos (RN-02) y da de alta la cuenta en el sistema de identidad
    (INT-06). Si el IdP falla no queda titular huérfano: la sesión se revierte
    al no hacer commit (C-06, EF-05)."""
    if body.tipo not in TIPOS:
        raise_err("ERR_SOLICITUD_INVALIDA", "tipo debe ser ESTUDIANTE, DOCENTE o EMPLEADO", 400)
    if body.tipo_carta not in TIPOS_CARTA:
        raise_err("ERR_SOLICITUD_INVALIDA",
                  f"tipo_carta debe ser una de {sorted(TIPOS_CARTA)}", 400)
    _validar_reglas_titular(body.tipo, body.tipo_carta, body.facultad_codigo,
                            body.escuela_codigo, body.carrera_codigo)
    if db.query(Titular).filter(Titular.identificador == body.identificador).first():
        raise_err("ERR_IDENTIFICADOR_DUPLICADO", "El identificador ya está registrado", 409)
    await _validar_adscripcion(body.facultad_codigo, body.escuela_codigo, body.carrera_codigo)
    t = Titular(**body.model_dump(), creado_por=actor.cuenta_id,
                ip_origen=request.client.host if request.client else None)
    db.add(t)
    db.flush()
    if body.tipo == "ESTUDIANTE":
        db.add(DatosAcademicos(titular_id=t.id, calidad="ESTUDIANTE", cuota_mensual=0))
    # INT-06: el IdP asigna el `sub`; es idempotente por identificador, así un
    # reintento tras un fallo de commit reconcilia sin duplicar la cuenta.
    sub = await externals.crear_cuenta_identidad(
        identificador=t.identificador, nombre=t.nombre_completo,
        correo=t.correo, rol=body.tipo)
    cuenta = db.query(Cuenta).filter(Cuenta.sub == sub).first()
    if cuenta is not None:
        if cuenta.titular_id not in (None, t.id):
            raise_err("ERR_IDENTIDAD_NO_DISPONIBLE",
                      "El sub devuelto por el sistema de identidad ya está asignado", 503)
        cuenta.titular_id = t.id
        cuenta.rol = body.tipo
        cuenta.activa = True
    else:
        cuenta = Cuenta(sub=sub, titular_id=t.id, rol=body.tipo, activa=True,
                        ip_origen=t.ip_origen)
        db.add(cuenta)
    util.bitacora(db, actor, "TITULAR_CREADO", entidad="titulares", entidad_id=t.id,
                  detalle={"identificador": t.identificador, "cuenta_sub": sub},
                  ip=request.client.host if request.client else None)
    db.commit()
    return _titular_json(t)


@router.get("/titulares")
async def listar_titulares(actor: Actor = Depends(exigir_staff), db: Session = Depends(get_db),
                           q: str | None = Query(None), estado: str | None = Query(None),
                           pagina: int = Query(1, ge=1), tamano: int = Query(50, ge=1, le=200)):
    query = db.query(Titular)
    if q:
        query = query.filter(Titular.identificador.ilike(f"%{q}%") |
                             Titular.nombre_completo.ilike(f"%{q}%"))
    if estado:
        query = query.filter(Titular.estado == estado)
    total = query.count()
    rows = query.order_by(Titular.id).offset((pagina - 1) * tamano).limit(tamano).all()
    return {"total": total, "pagina": pagina, "tamano": tamano,
            "items": [_titular_json(t) for t in rows]}


@router.get("/titulares/{tid}")
async def ver_titular(tid: int, actor: Actor = Depends(usuario_actual), db: Session = Depends(get_db)):
    t = _get_titular(db, tid)
    if not actor.es_staff:
        propio = titular_del_actor(actor, db)
        if propio.id != t.id:
            raise_err("ERR_ACCESO_DENEGADO", "Solo puedes ver tu propio expediente", 403)
    return _titular_json(t)


@router.patch("/titulares/{tid}")
async def editar_titular(tid: int, body: TitularPatch, request: Request,
                          actor: Actor = Depends(usuario_actual), db: Session = Depends(get_db)):
    """RN-19/RN-24: el Encargado edita todo; el Usuario solo sus campos de contacto."""
    t = _get_titular(db, tid)
    cambios = body.model_dump(exclude_unset=True)
    if not actor.es_staff:
        propio = titular_del_actor(actor, db)
        if propio.id != t.id:
            raise_err("ERR_ACCESO_DENEGADO", "Solo puedes editar tu propio expediente", 403)
        bloqueados = set(cambios) & CAMPOS_BLOQUEADOS_USUARIO
        if bloqueados:
            raise_err("ERR_CAMPO_BLOQUEADO", f"Campos no editables: {sorted(bloqueados)}", 403)
    toca_reglas = bool({"facultad_codigo", "escuela_codigo", "carrera_codigo",
                        "tipo_carta"} & set(cambios))
    if toca_reglas:
        _validar_reglas_titular(
            t.tipo,
            cambios.get("tipo_carta", t.tipo_carta),
            cambios.get("facultad_codigo", t.facultad_codigo),
            cambios.get("escuela_codigo", t.escuela_codigo),
            cambios.get("carrera_codigo", t.carrera_codigo))
        await _validar_adscripcion(cambios.get("facultad_codigo", t.facultad_codigo),
                                   cambios.get("escuela_codigo", t.escuela_codigo),
                                   cambios.get("carrera_codigo", t.carrera_codigo))
    for k, v in cambios.items():
        setattr(t, k, v)
    t.modificado_en = datetime.now(timezone.utc)
    t.modificado_por = actor.cuenta_id
    t.ip_origen = request.client.host if request.client else None
    util.bitacora(db, actor, "TITULAR_EDITADO", entidad="titulares", entidad_id=t.id,
                  detalle={"campos": sorted(cambios)}, ip=t.ip_origen)
    db.commit()
    return _titular_json(t)


@router.post("/titulares/{tid}/inactivacion", status_code=200)
async def inactivar_titular(tid: int, request: Request, actor: Actor = Depends(exigir_staff),
                             db: Session = Depends(get_db)):
    t = _get_titular(db, tid)
    if t.estado == "INACTIVO":
        raise_err("ERR_SOLICITUD_INVALIDA", "El titular ya está inactivo", 400)
    t.estado = "INACTIVO"
    t.modificado_en = datetime.now(timezone.utc)
    t.modificado_por = actor.cuenta_id
    t.ip_origen = request.client.host if request.client else None
    # INT-06: baja de la cuenta en el sistema de identidad. La inactivación
    # local es la fuente de verdad: si el IdP falla se conserva el cambio y la
    # desincronización queda en bitácora ERROR para reconciliación (EF-05).
    identidad = "sin_cuenta"
    cuenta = db.query(Cuenta).filter(Cuenta.titular_id == t.id).first()
    if cuenta is not None:
        cuenta.activa = False
        cuenta.modificado_en = t.modificado_en
        try:
            await externals.inactivar_cuenta_identidad(cuenta.sub)
            identidad = "ok"
        except ApiError:
            identidad = "error"
            util.bitacora(db, actor, "CUENTA_INACTIVACION_FALLIDA", resultado="ERROR",
                          entidad="cuentas", entidad_id=cuenta.id,
                          detalle={"sub": cuenta.sub}, ip=t.ip_origen)
    util.bitacora(db, actor, "TITULAR_INACTIVADO", entidad="titulares", entidad_id=t.id,
                  detalle={"estado_previo": "ACTIVO", "identidad": identidad}, ip=t.ip_origen)
    db.commit()
    return _titular_json(t)


@router.get("/catalogos/adscripciones")
async def catalogos_adscripciones(actor: Actor = Depends(usuario_actual),
                                  facultad: str | None = Query(None),
                                  escuela: str | None = Query(None),
                                  carreras: bool = Query(False),
                                  db: Session = Depends(get_db)):
    """INT-07 expuesta para formularios: sin filtros → facultades;
    ?facultad= → sus escuelas; ?escuela= o ?carreras=true → sus carreras
    (en el catálogo oficial de 2 niveles usar ?facultad=X&carreras=true)."""
    return await externals.catalogos(facultad=facultad, escuela=escuela,
                                     carreras=carreras)


# ---------- INT-14: mi expediente ----------

# ---------- elegibilidad y datos académicos (pantallas de staff) ----------

CALIDADES = {"ESTUDIANTE", "EGRESADO", "GRADUADO"}


class DatosAcademicosIn(BaseModel):
    calidad: str | None = None
    cum: float | None = Field(None, ge=0.0, le=10.0)
    carrera_finalizada: bool | None = None
    cuota_mensual: float | None = Field(None, ge=0.0)


async def _externo(fn, *args) -> dict:
    """Envuelve una consulta externa: si el sistema no responde, la pantalla
    muestra 'no disponible' en vez de tumbar todo el pre-check (RN-08)."""
    try:
        return {"disponible": True, **await fn(*args)}
    except ApiError:
        return {"disponible": False}


@router.get("/titulares/{tid}/elegibilidad")
async def elegibilidad(tid: int, actor: Actor = Depends(exigir_staff),
                       db: Session = Depends(get_db)):
    """Pre-chequeo para las pantallas 'Generar carné' y 'Emitir carta' (CU-02/CU-05):
    estado del titular, foto, datos académicos, solvencias externas y carnés."""
    t = _get_titular(db, tid)
    d = db.query(DatosAcademicos).filter(DatosAcademicos.titular_id == tid).first()
    foto = db.query(Fotografia).filter(Fotografia.titular_id == tid,
                                       Fotografia.es_activa.is_(True)) \
        .order_by(Fotografia.id.desc()).first()
    carne = db.query(Carne).filter(Carne.titular_id == tid) \
        .order_by(Carne.id.desc()).first()
    carta = db.query(CartaEgresado).filter(CartaEgresado.titular_id == tid).first()
    emitido = db.query(Carne.id).filter(Carne.titular_id == tid,
                                        Carne.estado == "EMITIDO").first()
    tramite = "RENOVACION" if emitido else "EMISION"
    monto = settings.arancel_primera_emision if tramite == "EMISION" else (
        settings.arancel_renovacion_estudiante if t.tipo == "ESTUDIANTE"
        else settings.arancel_renovacion_docente_empleado)
    solv = await _externo(externals.solvencia_colecturia, t.identificador, t.tipo, tramite)
    mult = await _externo(externals.multas_biblioteca, t.identificador)
    return {
        "titular": _titular_json(t),
        "datos_academicos": ({"calidad": d.calidad,
                              "cum": float(d.cum) if d.cum is not None else None,
                              "carrera_finalizada": d.carrera_finalizada,
                              "cuota_mensual": float(d.cuota_mensual)} if d else None),
        "foto": ({"id": foto.id, "estado": foto.estado, "es_activa": foto.es_activa,
                  "formato": foto.formato} if foto else None),
        "carne": ({"id": carne.id, "codigo": carne.codigo, "estado": carne.estado,
                   "tipo_tramite": carne.tipo_tramite,
                   "fecha_vencimiento": carne.fecha_vencimiento.isoformat()
                   if carne.fecha_vencimiento else None} if carne else None),
        "carta": ({"numero": carta.numero,
                   "fecha_emision": carta.fecha_emision.isoformat()
                   if carta.fecha_emision else None} if carta else None),
        "solvencia": solv,
        "multas": mult,
        "derecho_carne": {"tramite": tramite, "monto": monto},
    }


@router.put("/titulares/{tid}/datos-academicos")
async def editar_datos_academicos(tid: int, body: DatosAcademicosIn, request: Request,
                                  actor: Actor = Depends(exigir_staff),
                                  db: Session = Depends(get_db)):
    """CU-03/CA-03.2: el Encargado actualiza calidad académica, CUM, finalización
    y cuota mensual de un estudiante (RN-02)."""
    t = _get_titular(db, tid)
    if t.tipo != "ESTUDIANTE":
        raise_err("ERR_SOLICITUD_INVALIDA", "Los datos académicos solo aplican a ESTUDIANTE", 400)
    cambios = body.model_dump(exclude_unset=True)
    if "calidad" in cambios and cambios["calidad"] not in CALIDADES:
        raise_err("ERR_SOLICITUD_INVALIDA", f"calidad debe ser una de {sorted(CALIDADES)}", 400)
    if "cuota_mensual" in cambios and cambios["cuota_mensual"] is None:
        raise_err("ERR_SOLICITUD_INVALIDA", "cuota_mensual no puede ser nula", 400)
    d = db.query(DatosAcademicos).filter(DatosAcademicos.titular_id == tid).first()
    if d is None:
        d = DatosAcademicos(titular_id=tid, cuota_mensual=cambios.get("cuota_mensual", 0))
        db.add(d)
    for k, v in cambios.items():
        setattr(d, k, v)
    d.modificado_en = datetime.now(timezone.utc)
    d.modificado_por = actor.cuenta_id
    d.ip_origen = request.client.host if request.client else None
    util.bitacora(db, actor, "DATOS_ACADEMICOS_EDITADOS", entidad="datos_academicos",
                  entidad_id=tid, detalle={"campos": sorted(cambios)},
                  ip=d.ip_origen)
    db.commit()
    db.refresh(d)
    return {"titular_id": tid, "calidad": d.calidad,
            "cum": float(d.cum) if d.cum is not None else None,
            "carrera_finalizada": d.carrera_finalizada,
            "cuota_mensual": float(d.cuota_mensual)}


@router.get("/mi-expediente")
async def mi_expediente(actor: Actor = Depends(usuario_actual), db: Session = Depends(get_db)):
    t = titular_del_actor(actor, db)
    d = db.query(DatosAcademicos).filter(DatosAcademicos.titular_id == t.id).first()
    return {**_titular_json(t),
            "datos_academicos": ({"calidad": d.calidad,
                                  "cum": float(d.cum) if d.cum is not None else None,
                                  "carrera_finalizada": d.carrera_finalizada,
                                  "cuota_mensual": float(d.cuota_mensual)} if d else None),
            "campos_editables": ["telefono", "correo", "direccion"]}


@router.patch("/mi-expediente/contacto")
async def mi_contacto(body: ContactoPatch, request: Request,
                      actor: Actor = Depends(usuario_actual), db: Session = Depends(get_db)):
    t = titular_del_actor(actor, db)
    cambios = body.model_dump(exclude_unset=True)
    for k, v in cambios.items():
        setattr(t, k, v)
    t.modificado_en = datetime.now(timezone.utc)
    t.modificado_por = actor.cuenta_id
    util.bitacora(db, actor, "CONTACTO_EDITADO", entidad="titulares", entidad_id=t.id,
                  detalle={"campos": sorted(cambios)})
    db.commit()
    return _titular_json(t)


@router.get("/mi-solvencia")
async def mi_solvencia(actor: Actor = Depends(usuario_actual), db: Session = Depends(get_db)):
    """Panel de solvencia del titular autenticado (Colecturía + Biblioteca).

    Mismo criterio que elegibilidad: si un sistema externo no responde se
    devuelve disponible=false en vez de tumbar la vista (RN-08)."""
    t = titular_del_actor(actor, db)
    emitido = db.query(Carne.id).filter(Carne.titular_id == t.id,
                                        Carne.estado == "EMITIDO").first()
    tramite = "RENOVACION" if emitido else "EMISION"
    solv = await _externo(externals.solvencia_colecturia, t.identificador, t.tipo, tramite)
    mult = await _externo(externals.multas_biblioteca, t.identificador)
    return {"solvencia": solv, "multas": mult}


# ---------- INT-16: citas ----------

def _cita_json(c: CitaFoto) -> dict:
    return {"id": c.id, "titular_id": c.titular_id, "franja_id": c.franja_id,
            "estado": c.estado, "comprobante": c.comprobante,
            "solicitada_en": c.solicitada_en.isoformat() if c.solicitada_en else None,
            "atendida_en": c.atendida_en.isoformat() if c.atendida_en else None}


@router.get("/citas/franjas")
async def franjas(actor: Actor = Depends(usuario_actual), db: Session = Depends(get_db),
                  fecha: date | None = Query(None)):
    q = db.query(FranjaAtencion).filter(FranjaAtencion.activo.is_(True))
    if fecha:
        q = q.filter(FranjaAtencion.fecha == fecha)
    else:
        q = q.filter(FranjaAtencion.fecha >= date.today())
    rows = q.order_by(FranjaAtencion.fecha, FranjaAtencion.hora_inicio).limit(60).all()
    return {"items": [{"id": f.id, "fecha": f.fecha.isoformat(),
                       "hora_inicio": f.hora_inicio.isoformat(), "hora_fin": f.hora_fin.isoformat(),
                       "cupo_max": f.cupo_max, "cupos_ocupados": f.cupos_ocupados,
                       "disponibles": max(0, f.cupo_max - f.cupos_ocupados)} for f in rows]}


class CitaIn(BaseModel):
    franja_id: int


@router.post("/citas", status_code=201)
async def crear_cita(body: CitaIn, request: Request, actor: Actor = Depends(usuario_actual),
                     db: Session = Depends(get_db)):
    t = titular_del_actor(actor, db)
    if t.estado != "ACTIVO":
        raise_err("ERR_TITULAR_INACTIVO", "El titular está inactivo", 409)
    # Citas CONFIRMADA de franjas ya pasadas se cierran como NO_ASISTIO:
    # libera el índice único uq_cita_confirmada_titular y refleja que el
    # titular no se presentó (AJ-17: solo una CONFIRMADA bloquea).
    stale = (db.query(CitaFoto)
             .join(FranjaAtencion, FranjaAtencion.id == CitaFoto.franja_id)
             .filter(CitaFoto.titular_id == t.id, CitaFoto.estado == "CONFIRMADA",
                     FranjaAtencion.fecha < date.today()).all())
    for c in stale:
        c.estado = "NO_ASISTIO"
    if stale:
        db.flush()
    vigente = db.query(CitaFoto).filter(CitaFoto.titular_id == t.id,
                                        CitaFoto.estado == "CONFIRMADA").first()
    if vigente:
        raise_err("ERR_CITA_DUPLICADA", "Ya tienes una cita vigente", 409)
    f = db.query(FranjaAtencion).filter(FranjaAtencion.id == body.franja_id).first()
    if not f or not f.activo or f.fecha < date.today():
        raise_err("ERR_FRANJA_NO_DISPONIBLE", "La franja no está disponible", 422)
    if f.cupos_ocupados >= f.cupo_max:
        raise_err("ERR_SIN_CUPO", "La franja no tiene cupos disponibles", 409)
    f.cupos_ocupados += 1
    c = CitaFoto(titular_id=t.id, franja_id=f.id, estado="CONFIRMADA",
                 comprobante="CIT-" + secrets.token_hex(4).upper(),
                 creada_por=actor.cuenta_id, ip_origen=request.client.host if request.client else None)
    db.add(c)
    util.bitacora(db, actor, "CITA_CREADA", entidad="citas_foto", detalle={"comprobante": c.comprobante},
                  ip=c.ip_origen)
    db.commit()
    db.refresh(c)
    return _cita_json(c)


@router.get("/citas")
async def mis_citas(actor: Actor = Depends(usuario_actual), db: Session = Depends(get_db)):
    if actor.es_staff:
        rows = db.query(CitaFoto).order_by(CitaFoto.id.desc()).limit(100).all()
    else:
        t = titular_del_actor(actor, db)
        rows = db.query(CitaFoto).filter(CitaFoto.titular_id == t.id).all()
    return {"items": [_cita_json(c) for c in rows]}


@router.delete("/citas/{cid}", status_code=200)
async def cancelar_cita(cid: int, request: Request, actor: Actor = Depends(usuario_actual),
                        db: Session = Depends(get_db)):
    c = db.query(CitaFoto).filter(CitaFoto.id == cid).first()
    if not c:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "Cita no encontrada", 404)
    if not actor.es_staff:
        t = titular_del_actor(actor, db)
        if c.titular_id != t.id:
            raise_err("ERR_ACCESO_DENEGADO", "Solo puedes cancelar tu cita", 403)
    if c.estado != "CONFIRMADA":
        raise_err("ERR_SOLICITUD_INVALIDA", "Solo se cancelan citas confirmadas", 400)
    c.estado = "CANCELADA"
    f = db.query(FranjaAtencion).filter(FranjaAtencion.id == c.franja_id).first()
    if f and f.cupos_ocupados > 0:
        f.cupos_ocupados -= 1
    util.bitacora(db, actor, "CITA_CANCELADA", entidad="citas_foto", entidad_id=c.id,
                  ip=request.client.host if request.client else None)
    db.commit()
    return _cita_json(c)
