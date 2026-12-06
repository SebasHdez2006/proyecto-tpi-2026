"""Fotos (INT-11), carnés (INT-12) y cartas de egresado (INT-13)."""
import hashlib
import io
import secrets
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, File, Request, UploadFile
from fastapi.responses import Response
from PIL import Image
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import Actor, usuario_actual, exigir_staff, titular_del_actor
from app.core.errors import raise_err
from app.db.session import get_db
from app.models.domain import (CartaEgresado, Carne, CitaFoto, DatosAcademicos,
                               Fotografia, FotografiaArchivo, Titular)
from app.services import externals, util

router = APIRouter(tags=["documentos"])
MAX_FOTO = settings.foto_max_mb * 1024 * 1024


def _ip(request: Request):
    return request.client.host if request.client else None


def _foto_json(f: Fotografia) -> dict:
    return {"id": f.id, "titular_id": f.titular_id, "formato": f.formato,
            "tamano_bytes": f.tamano_bytes, "origen": f.origen, "estado": f.estado,
            "es_activa": f.es_activa, "cita_id": f.cita_id,
            "confirmada_en": f.confirmada_en.isoformat() if f.confirmada_en else None}


def _carne_json(c: Carne, db: Session) -> dict:
    t = db.query(Titular).filter(Titular.id == c.titular_id).first()
    return {"id": c.id, "codigo": c.codigo, "titular_id": c.titular_id,
            "titular": t.nombre_completo if t else None, "identificador": t.identificador if t else None,
            "fotografia_id": c.fotografia_id, "tipo_tramite": c.tipo_tramite,
            "estado": c.estado, "sustituido_por": c.sustituido_por,
            "fecha_emision": c.fecha_emision.isoformat() if c.fecha_emision else None,
            "fecha_vencimiento": c.fecha_vencimiento.isoformat() if c.fecha_vencimiento else None,
            "monto_derecho": float(c.monto_derecho), "datos_qr": c.datos_qr}


# ---------- INT-11: fotografías ----------

async def _guardar_foto(db: Session, actor: Actor, titular_id: int, data: bytes,
                        origen: str, cita_id: int | None, request: Request) -> Fotografia:
    """Valida formato/tamaño y persiste foto + archivo con checksum."""
    try:
        img = Image.open(io.BytesIO(data))
        img.verify()
    except Exception:
        raise_err("ERR_FOTO_FORMATO_INVALIDO", "El archivo no es una imagen JPG/PNG válida", 422)
    fmt = {"JPEG": "JPG", "PNG": "PNG"}.get(getattr(img, "format", ""), None)
    if not fmt:
        raise_err("ERR_FOTO_FORMATO_INVALIDO", "Solo se aceptan JPG o PNG", 422)
    if len(data) > MAX_FOTO:
        raise_err("ERR_FOTO_FORMATO_INVALIDO", f"La foto excede {settings.foto_max_mb} MB", 422)
    sha = hashlib.sha256(data).hexdigest()
    # una sola foto activa por titular (índice parcial): desactivar las demás
    db.query(Fotografia).filter(Fotografia.titular_id == titular_id,
                                Fotografia.es_activa.is_(True)).update({"es_activa": False})
    f = Fotografia(titular_id=titular_id, formato=fmt, tamano_bytes=len(data), origen=origen,
                   estado="CARGADA", es_activa=True, cita_id=cita_id, subida_por=actor.cuenta_id,
                   ip_origen=_ip(request))
    db.add(f)
    db.flush()
    db.add(FotografiaArchivo(fotografia_id=f.id, contenido=data, checksum_sha256=sha))
    return f


def _titular_de(actor: Actor, db: Session, tid: int | None) -> Titular:
    if actor.es_staff:
        t = db.query(Titular).filter(Titular.id == tid).first() if tid is not None \
            else titular_del_actor(actor, db)
    else:
        propio = titular_del_actor(actor, db)
        if tid is not None and propio.id != tid:
            raise_err("ERR_ACCESO_DENEGADO", "Solo tu propio expediente", 403)
        t = propio
    if not t:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "Titular no encontrado", 404)
    if t.estado != "ACTIVO":
        raise_err("ERR_TITULAR_INACTIVO", "El titular está inactivo", 409)
    return t


@router.get("/titulares/{tid}/fotografias")
async def listar_fotos(tid: int, actor: Actor = Depends(usuario_actual), db: Session = Depends(get_db)):
    if not actor.es_staff:
        propio = titular_del_actor(actor, db)
        if propio.id != tid:
            raise_err("ERR_ACCESO_DENEGADO", "Solo tus propias fotos", 403)
    rows = db.query(Fotografia).filter(Fotografia.titular_id == tid).order_by(Fotografia.id.desc()).all()
    return {"items": [_foto_json(f) for f in rows]}


@router.get("/fotografias/pendientes")
async def fotos_pendientes(actor: Actor = Depends(exigir_staff), db: Session = Depends(get_db)):
    """Cola de gestión presencial (Fig. 17): fotos CARGADA esperando confirmación."""
    rows = (db.query(Fotografia, Titular)
            .join(Titular, Titular.id == Fotografia.titular_id)
            .filter(Fotografia.estado == "CARGADA")
            .order_by(Fotografia.id.desc()).limit(100).all())
    vinculada = {r[0] for r in db.query(Carne.fotografia_id)
                 .filter(Carne.fotografia_id.in_([f.id for f, _ in rows] or [0])).all()}
    return {"items": [{"id": f.id, "titular_id": f.titular_id,
                       "identificador": t.identificador, "titular": t.nombre_completo,
                       "estado": f.estado, "formato": f.formato,
                       "tamano_bytes": f.tamano_bytes, "origen": f.origen,
                       "creado_en": f.creado_en.isoformat() if f.creado_en else None,
                       "vinculada_a_carne": f.id in vinculada} for f, t in rows]}


@router.post("/titulares/{tid}/fotografias", status_code=201)
async def subir_foto(tid: int, request: Request, file: UploadFile = File(...),
                      actor: Actor = Depends(usuario_actual), db: Session = Depends(get_db)):
    t = _titular_de(actor, db, tid)
    data = await file.read()
    origen = "TOMA_PRESENCIAL" if actor.es_staff else "CARGA_PREVIA"
    cita = db.query(CitaFoto).filter(CitaFoto.titular_id == t.id,
                                     CitaFoto.estado == "CONFIRMADA").first()
    f = await _guardar_foto(db, actor, t.id, data, origen,
                            cita.id if cita else None, request)
    util.bitacora(db, actor, "FOTO_CARGADA", entidad="fotografias", entidad_id=f.id,
                  detalle={"origen": origen, "tamano": len(data)}, ip=_ip(request))
    db.commit()
    db.refresh(f)
    return _foto_json(f)


@router.get("/fotografias/{fid}/contenido")
async def contenido_foto(fid: int, actor: Actor = Depends(usuario_actual), db: Session = Depends(get_db)):
    f = db.query(Fotografia).filter(Fotografia.id == fid).first()
    if not f:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "Foto no encontrada", 404)
    if not actor.es_staff:
        propio = titular_del_actor(actor, db)
        if propio.id != f.titular_id:
            raise_err("ERR_ACCESO_DENEGADO", "Solo tus propias fotos", 403)
    if not f.archivo:
        raise_err("ERR_FOTOS_NO_DISPONIBLE", "Sin contenido de foto", 503)
    mime = "image/png" if f.formato == "PNG" else "image/jpeg"
    return Response(content=bytes(f.archivo.contenido), media_type=mime)


@router.put("/fotografias/{fid}")
async def reemplazar_foto(fid: int, request: Request, file: UploadFile = File(...),
                          actor: Actor = Depends(usuario_actual), db: Session = Depends(get_db)):
    f = db.query(Fotografia).filter(Fotografia.id == fid).first()
    if not f:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "Foto no encontrada", 404)
    if f.estado == "CONFIRMADA":
        raise_err("ERR_SOLICITUD_INVALIDA", "No se puede reemplazar una foto confirmada", 409)
    if not actor.es_staff and f.titular_id != titular_del_actor(actor, db).id:
        raise_err("ERR_ACCESO_DENEGADO", "Solo tus propias fotos", 403)
    vinculado = db.query(Carne).filter(Carne.fotografia_id == f.id).first()
    if vinculado:
        raise_err("ERR_FOTO_VINCULADA", "La foto está vinculada a un carné", 409)
    data = await file.read()
    nuevo = await _guardar_foto(db, actor, f.titular_id, data,
                                f.origen, f.cita_id, request)
    db.delete(f)  # la relación cascade elimina el archivo
    db.flush()
    util.bitacora(db, actor, "FOTO_REEMPLAZADA", entidad="fotografias", entidad_id=nuevo.id,
                  detalle={"reemplaza": fid}, ip=_ip(request))
    db.commit()
    db.refresh(nuevo)
    return _foto_json(nuevo)


class ConfirmacionIn(BaseModel):
    presente: bool = False


@router.post("/fotografias/{fid}/confirmacion")
async def confirmar_foto(fid: int, body: ConfirmacionIn, request: Request,
                         actor: Actor = Depends(exigir_staff), db: Session = Depends(get_db)):
    """Solo staff confirma; exige presente=true (presencial)."""
    if not body.presente:
        raise_err("ERR_PRESENCIA_REQUERIDA", "La confirmación presencial exige presente=true", 422)
    f = db.query(Fotografia).filter(Fotografia.id == fid).first()
    if not f:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "Foto no encontrada", 404)
    if f.estado == "CONFIRMADA":
        raise_err("ERR_SOLICITUD_INVALIDA", "La foto ya está confirmada", 409)
    # desactivar otras activas del titular
    db.query(Fotografia).filter(Fotografia.titular_id == f.titular_id,
                                Fotografia.id != f.id, Fotografia.es_activa.is_(True)
                                ).update({"es_activa": False})
    f.estado = "CONFIRMADA"
    f.es_activa = True
    f.confirmada_en = datetime.now(timezone.utc)
    f.confirmada_por = actor.cuenta_id
    f.modificado_en = f.confirmada_en
    f.modificado_por = actor.cuenta_id
    f.ip_origen = _ip(request)
    # la foto queda ligada a la cita que la originó: la cita pasa a ATENDIDA
    # (AJ-17: solo CONFIRMADA cuenta como vigente para una nueva reserva).
    if f.cita_id:
        cita = db.query(CitaFoto).filter(CitaFoto.id == f.cita_id,
                                       CitaFoto.estado == "CONFIRMADA").first()
        if cita:
            cita.estado = "ATENDIDA"
            cita.atendida_en = f.confirmada_en
    util.bitacora(db, actor, "FOTO_CONFIRMADA", entidad="fotografias", entidad_id=f.id, ip=f.ip_origen)
    db.commit()
    return _foto_json(f)


@router.delete("/fotografias/{fid}", status_code=204)
async def eliminar_foto(fid: int, request: Request, actor: Actor = Depends(usuario_actual),
                        db: Session = Depends(get_db)):
    f = db.query(Fotografia).filter(Fotografia.id == fid).first()
    if not f:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "Foto no encontrada", 404)
    if not actor.es_staff and f.titular_id != titular_del_actor(actor, db).id:
        raise_err("ERR_ACCESO_DENEGADO", "Solo tus propias fotos", 403)
    # carnes.fotografia_id es ON DELETE RESTRICT: cualquier carné (incluso
    # SUSTITUIDO/ANULADO) bloquea el borrado físico de la foto.
    vinculado = db.query(Carne).filter(Carne.fotografia_id == f.id).first()
    if vinculado:
        raise_err("ERR_FOTO_VINCULADA", "La foto está vinculada a un carné", 409)
    util.bitacora(db, actor, "FOTO_ELIMINADA", entidad="fotografias", entidad_id=f.id,
                  ip=_ip(request))
    db.delete(f)
    db.commit()
    return Response(status_code=204)


# ---------- INT-12: carnés ----------

def _generar_codigo(db: Session) -> str:
    """Código ^[A-Z]{2}[0-9]{5}$ único (ck_carne_codigo)."""
    for _ in range(50):
        pref = "".join(secrets.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(2))
        cod = f"{pref}{secrets.randbelow(100000):05d}"
        if not db.query(Carne).filter(Carne.codigo == cod).first():
            return cod
    raise_err("ERR_SOLICITUD_INVALIDA", "No se pudo generar el código", 500)


class CarneIn(BaseModel):
    titular_id: int
    fotografia_id: int
    tipo_tramite: str = "EMISION"
    idempotency_key: uuid.UUID | None = None


def _derecho(tipo_tramite: str, tipo_titular: str) -> Decimal:
    if tipo_tramite == "EMISION":
        return settings.arancel_primera_emision
    if tipo_titular == "ESTUDIANTE":
        return settings.arancel_renovacion_estudiante
    return settings.arancel_renovacion_docente_empleado


async def _verificar_requisitos(db: Session, t: Titular, actor: Actor,
                                tipo_tramite: str) -> Fotografia:
    """Solvencia Colecturía + Biblioteca + foto confirmada (RN-08, EF-10/11)."""
    solv = await externals.solvencia_colecturia(t.identificador, t.tipo, tipo_tramite)
    if not solv.get("solvente"):
        raise_err("ERR_INSOLVENCIA_COLECTURIA", "Deuda pendiente en Colecturía", 422)
    mult = await externals.multas_biblioteca(t.identificador)
    if not mult.get("solvente"):
        raise_err("ERR_MULTAS_BIBLIOTECA", "Multas pendientes en Biblioteca", 422)
    fid = _foto_actual_id(db, t.id)
    f = db.query(Fotografia).filter(Fotografia.id == fid).first() if fid else None
    if not f or f.estado != "CONFIRMADA" or not f.es_activa:
        raise_err("ERR_FOTO_SIN_CONFIRMAR", "Se requiere una foto confirmada activa", 422)
    return f


def _foto_actual_id(db: Session, titular_id: int) -> int | None:
    f = db.query(Fotografia).filter(Fotografia.titular_id == titular_id,
                                    Fotografia.es_activa.is_(True),
                                    Fotografia.estado == "CONFIRMADA").first()
    return f.id if f else None


@router.post("/carnes", status_code=201)
async def emitir_carne(body: CarneIn, request: Request, actor: Actor = Depends(exigir_staff),
                       db: Session = Depends(get_db)):
    """Emisión de carné con idempotencia (AJ-19) y un solo EMITIDO por titular."""
    if body.idempotency_key:
        prev = db.query(Carne).filter(Carne.idempotency_key == body.idempotency_key).first()
        if prev:
            return _carne_json(prev, db)
    t = db.query(Titular).filter(Titular.id == body.titular_id).first()
    if not t:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "Titular no encontrado", 404)
    if t.estado != "ACTIVO":
        raise_err("ERR_TITULAR_INACTIVO", "El titular está inactivo", 409)
    if body.tipo_tramite not in ("EMISION", "RENOVACION"):
        raise_err("ERR_SOLICITUD_INVALIDA", "tipo_tramite debe ser EMISION o RENOVACION", 400)
    foto = await _verificar_requisitos(db, t, actor, body.tipo_tramite)
    if foto.id != body.fotografia_id:
        raise_err("ERR_SOLICITUD_INVALIDA", "La fotografía indicada no es la activa confirmada", 400)
    emitido = db.query(Carne).filter(Carne.titular_id == t.id, Carne.estado == "EMITIDO").first()
    if emitido:
        if body.tipo_tramite == "EMISION":
            raise_err("ERR_CARNE_YA_EMITIDO", "El titular ya tiene un carné emitido", 409)
        # renovación atómica: ANULADO libera el cupo EMITIDO; tras insertar el
        # nuevo se marca SUSTITUIDO con sustituido_por (ck_carne_sustitucion).
        emitido.estado = "ANULADO"
        db.flush()
    codigo = _generar_codigo(db)
    venc = date.today() + timedelta(days=settings.carne_vigencia_dias)
    qr = util.qr_payload(codigo, t.nombre_completo, t.tipo, venc)
    c = Carne(codigo=codigo, titular_id=t.id, fotografia_id=foto.id,
              tipo_tramite=body.tipo_tramite, estado="EMITIDO", idempotency_key=body.idempotency_key,
              fecha_vencimiento=venc, monto_derecho=_derecho(body.tipo_tramite, t.tipo),
              datos_qr=qr, emitido_por=actor.cuenta_id, ip_origen=_ip(request))
    db.add(c)
    db.flush()
    if emitido:
        emitido.estado = "SUSTITUIDO"
        emitido.sustituido_por = c.id
        db.flush()
    util.bitacora(db, actor, "CARNE_EMITIDO", entidad="carnes", entidad_id=c.codigo,
                  detalle={"tipo_tramite": body.tipo_tramite, "titular": t.identificador},
                  ip=_ip(request))
    db.commit()
    db.refresh(c)
    return _carne_json(c, db)


@router.get("/carnes/{codigo}")
async def ver_carne(codigo: str, actor: Actor = Depends(usuario_actual), db: Session = Depends(get_db)):
    c = db.query(Carne).filter(Carne.codigo == codigo).first()
    if not c:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "Carné no encontrado", 404)
    if not actor.es_staff:
        propio = titular_del_actor(actor, db)
        if propio.id != c.titular_id:
            raise_err("ERR_ACCESO_DENEGADO", "Solo tu propio carné", 403)
    return _carne_json(c, db)


@router.get("/carnes/{codigo}/imprimible")
async def carne_imprimible(codigo: str, actor: Actor = Depends(exigir_staff), db: Session = Depends(get_db)):
    c = db.query(Carne).filter(Carne.codigo == codigo).first()
    if not c:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "Carné no encontrado", 404)
    return {**_carne_json(c, db),
            "foto_url": f"/api/v1/fotografias/{c.fotografia_id}/contenido"}


@router.get("/carnes/{codigo}/verificacion")
async def verificar_carne(codigo: str, db: Session = Depends(get_db)):
    """Verificación pública del QR (INT-12): validez, estado y vigencia."""
    c = db.query(Carne).filter(Carne.codigo == codigo).first()
    if not c:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "Carné no encontrado", 404)
    hoy = date.today()
    vigente = c.estado == "EMITIDO" and c.fecha_vencimiento is not None and c.fecha_vencimiento >= hoy
    return {"codigo": c.codigo, "estado": c.estado, "vigente": vigente,
            "fecha_emision": c.fecha_emision.date().isoformat() if c.fecha_emision else None,
            "fecha_vencimiento": c.fecha_vencimiento.isoformat() if c.fecha_vencimiento else None,
            "datos_qr": c.datos_qr}


@router.get("/titulares/{tid}/carne")
async def carne_del_titular(tid: int, actor: Actor = Depends(usuario_actual), db: Session = Depends(get_db)):
    if not actor.es_staff:
        propio = titular_del_actor(actor, db)
        if propio.id != tid:
            raise_err("ERR_ACCESO_DENEGADO", "Solo tu propio carné", 403)
    c = db.query(Carne).filter(Carne.titular_id == tid, Carne.estado == "EMITIDO").first()
    if not c:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "El titular no tiene carné emitido", 404)
    return _carne_json(c, db)


# ---------- INT-13: carta de egresado ----------

class CartaIn(BaseModel):
    titular_id: int
    idempotency_key: uuid.UUID | None = None


def _carta_json(c: CartaEgresado) -> dict:
    return {"id": c.id, "numero": c.numero, "titular_id": c.titular_id,
            "calidad_al_emitir": c.calidad_al_emitir, "cum_al_emitir": float(c.cum_al_emitir),
            "fecha_emision": c.fecha_emision.isoformat() if c.fecha_emision else None}


@router.post("/cartas-egresado", status_code=201)
async def emitir_carta(body: CartaIn, request: Request, actor: Actor = Depends(exigir_staff),
                       db: Session = Depends(get_db)):
    """Carta de egresado: solo EGRESADO, CUM>=7.0, una vigente por titular (uq)."""
    if body.idempotency_key:
        prev = db.query(CartaEgresado).filter(CartaEgresado.idempotency_key == body.idempotency_key).first()
        if prev:
            return _carta_json(prev)
    t = db.query(Titular).filter(Titular.id == body.titular_id).first()
    if not t:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "Titular no encontrado", 404)
    if t.estado != "ACTIVO":
        raise_err("ERR_TITULAR_INACTIVO", "El titular está inactivo", 409)
    d = db.query(DatosAcademicos).filter(DatosAcademicos.titular_id == t.id).first()
    if not d or d.calidad != "EGRESADO" or not d.carrera_finalizada:
        raise_err("ERR_REQUISITOS_CARTA_NO_CUMPLIDOS", "Solo para egresados con carrera finalizada", 422)
    if d.cum is None or d.cum < Decimal("7.0") or d.cum > Decimal("10.0"):
        raise_err("ERR_REQUISITOS_CARTA_NO_CUMPLIDOS", "El CUM debe estar entre 7.0 y 10.0", 422)
    # RF-17: solvencia de matrícula/mensualidades (Colecturía) y multas (Biblioteca)
    solv = await externals.solvencia_colecturia(t.identificador, t.tipo, "CARTA")
    if not solv.get("solvente"):
        raise_err("ERR_INSOLVENCIA_COLECTURIA", "Deuda pendiente en Colecturía", 422)
    mult = await externals.multas_biblioteca(t.identificador)
    if not mult.get("solvente"):
        raise_err("ERR_MULTAS_BIBLIOTECA", "Multas pendientes en Biblioteca", 422)
    if db.query(CartaEgresado).filter(CartaEgresado.titular_id == t.id).first():
        raise_err("ERR_SOLICITUD_INVALIDA", "El titular ya tiene una carta de egresado", 409)
    numero = "CE-" + secrets.token_hex(4).upper()
    c = CartaEgresado(numero=numero, titular_id=t.id, calidad_al_emitir="EGRESADO",
                      cum_al_emitir=d.cum, idempotency_key=body.idempotency_key,
                      emitida_por=actor.cuenta_id, ip_origen=_ip(request))
    db.add(c)
    util.bitacora(db, actor, "CARTA_EMITIDA", entidad="cartas_egresado", entidad_id=numero,
                  detalle={"titular": t.identificador, "cum": float(d.cum)}, ip=_ip(request))
    db.commit()
    db.refresh(c)
    return _carta_json(c)


@router.get("/titulares/{tid}/carta")
async def carta_del_titular(tid: int, actor: Actor = Depends(usuario_actual),
                            db: Session = Depends(get_db)):
    """Carta de egresado del titular (propia para el usuario, cualquiera para staff)."""
    if not actor.es_staff:
        propio = titular_del_actor(actor, db)
        if propio.id != tid:
            raise_err("ERR_ACCESO_DENEGADO", "Solo tu propia carta", 403)
    c = db.query(CartaEgresado).filter(CartaEgresado.titular_id == tid).first()
    if not c:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "El titular no tiene carta de egresado", 404)
    return _carta_json(c)


@router.get("/cartas-egresado/{numero}")
async def ver_carta(numero: str, actor: Actor = Depends(usuario_actual), db: Session = Depends(get_db)):
    c = db.query(CartaEgresado).filter(CartaEgresado.numero == numero).first()
    if not c:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "Carta no encontrada", 404)
    if not actor.es_staff and c.titular_id != titular_del_actor(actor, db).id:
        raise_err("ERR_ACCESO_DENEGADO", "Solo tu propia carta", 403)
    t = db.query(Titular).filter(Titular.id == c.titular_id).first()
    return {**_carta_json(c), "nombre_titular": t.nombre_completo if t else None,
            "identificador": t.identificador if t else None}


@router.get("/cartas-egresado/{numero}/documento")
async def carta_documento(numero: str, actor: Actor = Depends(usuario_actual), db: Session = Depends(get_db)):
    """Representación imprimible (HTML simple) de la carta."""
    c = db.query(CartaEgresado).filter(CartaEgresado.numero == numero).first()
    if not c:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "Carta no encontrada", 404)
    if not actor.es_staff and c.titular_id != titular_del_actor(actor, db).id:
        raise_err("ERR_ACCESO_DENEGADO", "Solo tu propia carta", 403)
    t = db.query(Titular).filter(Titular.id == c.titular_id).first()
    html = f"""<!doctype html><html><head><meta charset="utf-8"><title>Carta {c.numero}</title>
<style>body{{font-family:serif;max-width:700px;margin:2em auto}}</style></head><body>
<h2>Universidad — Carné Institucional</h2>
<p>Carta de egresado N.º <b>{c.numero}</b></p>
<p>Se hace constar que <b>{t.nombre_completo if t else ''}</b>
(identificador {t.identificador if t else ''}) ha egresado con calidad
<b>{c.calidad_al_emitir}</b> y CUM <b>{c.cum_al_emitir}</b>.</p>
<p>Emitida el {c.fecha_emision.date().isoformat() if c.fecha_emision else ''}.</p>
</body></html>"""
    return Response(content=html, media_type="text/html")
