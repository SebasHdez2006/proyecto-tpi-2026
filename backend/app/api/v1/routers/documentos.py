"""Fotos (INT-11), carnés (INT-12) y cartas de egresado (INT-13).

Los tres documentos del sistema comparten el mismo patrón: validación de
reglas de negocio → llamada a sistemas externos (solvencia/multas) →
operación transaccional en BD → bitácora → commit.

- **Fotos**: subida/validación de JPG/PNG, confirmación presencial por staff
  (RN-05), una sola foto activa por titular, borrado condicionado (RN-10).
- **Carnés**: emisión/renovación con idempotencia (AJ-19), un solo EMITIDO
  por titular, QR firmado HMAC (AJ-18), verificación pública.
- **Cartas**: emisión solo a egresados solventes con CUM ≥ 7.0 (RN-18);
  documento append-only con representación imprimible.
"""
import hashlib
import io
import secrets
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, File, Request, UploadFile
from fastapi.responses import JSONResponse, Response
from PIL import Image
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import (Actor, cualquiera_auth, usuario_actual, exigir_staff,
                           titular_del_actor)
from app.core.errors import raise_err
from app.db.session import get_db
from app.models.domain import (CartaEgresado, Carne, CitaFoto, DatosAcademicos,
                               Fotografia, FotografiaArchivo, Titular)
from app.services import externals, util

# Router del dominio documentos: fotos, carnés y cartas bajo /api/v1.
router = APIRouter(tags=["documentos"])

# Tope físico de la foto en bytes (FOTO_MAX_MB * 1 MiB); la validación real
# también la hace Pillow al abrir la imagen (formato real, no extensión).
MAX_FOTO = settings.foto_max_mb * 1024 * 1024


def _fallo_fotos(request: Request) -> None:
    """Inyección de fallo del almacén de fotos para las suites ST (EF-10).

    En STUB/PRUEBAS la cabecera ``X-ST-Fallo: fotos`` simula que el almacén
    BYTEA no responde: los endpoints que leen/escriben fotos responden 503
    ERR_FOTOS_NO_DISPONIBLE, igual que un fallo real de almacenamiento.
    Nunca aplica en PRODUCCION ni con integraciones REAL.
    """
    if (settings.integracion_modo == "STUB" and settings.app_entorno != "PRODUCCION"
            and request.headers.get("x-st-fallo") == "fotos"):
        raise_err("ERR_FOTOS_NO_DISPONIBLE", "Almacén de fotos no disponible (inyección ST)", 503)


def _ip(request: Request):
    """IP del cliente para auditoría; None si no hay client (tests)."""
    return request.client.host if request.client else None


def _foto_json(f: Fotografia) -> dict:
    """Serializa una foto (metadatos, nunca el binario) a JSON."""
    return {"id": f.id, "titular_id": f.titular_id, "formato": f.formato,
            "tamano_bytes": f.tamano_bytes, "origen": f.origen, "estado": f.estado,
            "es_activa": f.es_activa, "cita_id": f.cita_id,
            "confirmada_en": f.confirmada_en.isoformat() if f.confirmada_en else None}


def _carne_json(c: Carne, db: Session) -> dict:
    """Serializa un carné a JSON incluyendo datos del titular (nombre e
    identificador) para que la UI no necesite una segunda consulta."""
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
    """Valida formato/tamaño y persiste foto + archivo con checksum.

    Es el punto único de entrada de imágenes (subida del usuario y toma
    presencial del staff pasan por aquí): Pillow verifica que el contenido
    sea realmente JPG/PNG (no solo la extensión), se calcula el SHA-256 del
    binario y se desactivan las fotos activas previas del titular.
    """
    if not data:
        # Archivo vacío: ni siquiera llega a Pillow — 422 (el body multipart
        # llegó pero sin contenido útil).
        raise_err("ERR_FOTO_FORMATO_INVALIDO", "El archivo está vacío", 422)
    try:
        # Pillow abre y verifica la imagen de verdad: detecta formatos
        # reales y archivos corruptos que un simple check de extensión no vería.
        img = Image.open(io.BytesIO(data))
        img.verify()
    except Exception:
        raise_err("ERR_FOTO_FORMATO_INVALIDO", "El archivo no es una imagen JPG/PNG válida", 400)
    # img.format devuelve 'JPEG'/'PNG' mayúsculas; se normaliza al dominio
    # de la tabla (JPG|PNG) que usa también el CHECK del DDL.
    fmt = {"JPEG": "JPG", "PNG": "PNG"}.get(getattr(img, "format", ""), None)
    if not fmt:
        raise_err("ERR_FOTO_FORMATO_INVALIDO", "Solo se aceptan JPG o PNG", 400)
    if len(data) > MAX_FOTO:
        raise_err("ERR_FOTO_TAMANO_EXCEDIDO", f"La foto excede {settings.foto_max_mb} MB", 400)
    sha = hashlib.sha256(data).hexdigest()
    # una sola foto activa por titular (índice parcial): desactivar las demás
    # ANTES de insertar la nueva — así nunca hay dos es_activa=True a la vez.
    db.query(Fotografia).filter(Fotografia.titular_id == titular_id,
                                Fotografia.es_activa.is_(True)).update({"es_activa": False})
    # La foto nace CARGADA (pendiente de confirmación presencial) y activa;
    # estado/origen los fija el llamador según quién la subió.
    f = Fotografia(titular_id=titular_id, formato=fmt, tamano_bytes=len(data), origen=origen,
                   estado="CARGADA", es_activa=True, cita_id=cita_id, subida_por=actor.cuenta_id,
                   ip_origen=_ip(request))
    db.add(f)
    # flush() para tener f.id antes de insertar el archivo (FK 1:1).
    db.flush()
    # El binario va en tabla aparte (BYTEA): la metadata en fotografias es
    # lo que consultan las listas; el contenido solo se sirve bajo demanda.
    db.add(FotografiaArchivo(fotografia_id=f.id, contenido=data, checksum_sha256=sha))
    return f


def _titular_de(actor: Actor, db: Session, tid: int | None) -> Titular:
    """Resuelve el titular sobre el que opera una foto.

    - Staff: puede operar sobre cualquier titular (tid explícito) o, si no
      se da, sobre el suyo propio (caso raro: staff con expediente).
    - Usuario: siempre sobre su propio titular (RN-25); si pide otro → 403.
    Además exige titular ACTIVO (RN-01: inactivos no reciben servicio).
    """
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
    """Historial de fotos de un titular (más reciente primero).

    El usuario solo ve las suyas; el staff ve cualquiera. Nunca devuelve el
    binario — para eso está /fotografias/{fid}/contenido.
    """
    if not actor.es_staff:
        propio = titular_del_actor(actor, db)
        if propio.id != tid:
            raise_err("ERR_ACCESO_DENEGADO", "Solo tus propias fotos", 403)
    rows = db.query(Fotografia).filter(Fotografia.titular_id == tid).order_by(Fotografia.id.desc()).all()
    return {"items": [_foto_json(f) for f in rows]}


@router.get("/fotografias/pendientes")
async def fotos_pendientes(actor: Actor = Depends(exigir_staff), db: Session = Depends(get_db)):
    """Cola de gestión presencial (Fig. 17): fotos CARGADA esperando confirmación.

    Devuelve las últimas 100 fotos pendientes con datos del titular y un flag
    ``vinculada_a_carne`` para que el staff sepa cuáles ya no se pueden borrar
    (porque un carné las referencia, RN-10).
    """
    rows = (db.query(Fotografia, Titular)
            .join(Titular, Titular.id == Fotografia.titular_id)
            .filter(Fotografia.estado == "CARGADA")
            .order_by(Fotografia.id.desc()).limit(100).all())
    # Consulta aparte de qué fotos de la página están referenciadas por algún
    # carné (cualquier estado): es lo que bloquea el borrado físico (RN-10).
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
    """Sube una foto para un titular (CU-01, RN-05/RN-14).

    El origen se deduce del rol: si la sube el staff es TOMO_PRESENCIAL
    (ventanilla); si la sube el propio usuario es CARGA_PREVIA (desde la PWA,
    pendiente de confirmación presencial). Si el titular tiene una cita
    CONFIRMADA vigente, la foto queda ligada a ella (cita_id).
    """
    _fallo_fotos(request)
    _fallo_fotos(request)
    t = _titular_de(actor, db, tid)
    await _verificar_derecho_foto(db, t.id)
    data = await file.read()
    origen = "TOMA_PRESENCIAL" if actor.es_staff else "CARGA_PREVIA"
    # Si hay una cita CONFIRMADA del titular, la foto se asocia a ella: es la
    # cita que habilitó esta toma (RN-05). Solo una puede estar vigente.
    cita = db.query(CitaFoto).filter(CitaFoto.titular_id == t.id,
                                     CitaFoto.estado == "CONFIRMADA").first()
    f = await _guardar_foto(db, actor, t.id, data, origen,
                            cita.id if cita else None, request)
    if actor.es_staff:
        # La toma presencial ES la confirmación (RN-05): el staff que captura
        # la foto en ventanilla la deja CONFIRMADA de una vez, sin segunda
        # pasada por /confirmacion.
        f.estado = "CONFIRMADA"
        f.confirmada_en = datetime.now(timezone.utc)
        f.confirmada_por = actor.cuenta_id
    util.bitacora(db, actor, "FOTO_CARGADA", entidad="fotografias", entidad_id=f.id,
                  detalle={"origen": origen, "tamano": len(data)}, ip=_ip(request))
    db.commit()
    db.refresh(f)
    return _foto_json(f)


@router.get("/fotografias/{fid}/contenido")
async def contenido_foto(fid: int, request: Request, actor: Actor = Depends(usuario_actual),
                         db: Session = Depends(get_db)):
    """Sirve el binario de una foto (image/jpeg|png).

    Misma regla de propiedad que el resto: usuario solo las suyas, staff
    cualquiera. El contenido vive en fotografia_archivos (BYTEA); si falta
    es un 503 de almacén de fotos (EF-10).
    """
    _fallo_fotos(request)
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
    """Reemplaza el contenido de una foto: crea una NUEVA y borra la vieja.

    No se edita in-place porque la foto puede estar referenciada por un
    carné (fotografia_id es FK): reemplazar = nuevo registro + delete del
    anterior (que el cascade elimina también el archivo BYTEA). La foto
    nueva hereda origen y cita_id de la anterior.
    """
    _fallo_fotos(request)
    f = db.query(Fotografia).filter(Fotografia.id == fid).first()
    if not f:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "Foto no encontrada", 404)
    if f.estado == "CONFIRMADA":
        # Una foto confirmada no se puede reemplazar: ya es la foto "oficial"
        # que puede estar en un carné vigente — habría que emitir uno nuevo.
        raise_err("ERR_SOLICITUD_INVALIDA", "No se puede reemplazar una foto confirmada", 409)
    if not actor.es_staff and f.titular_id != titular_del_actor(actor, db).id:
        raise_err("ERR_ACCESO_DENEGADO", "Solo tus propias fotos", 403)
    # Si la foto está referenciada por un carné (aunque esté SUSTITUIDO o
    # ANULADO), no se puede borrar — ON DELETE RESTRICT en la FK lo impide.
    vinculado = db.query(Carne).filter(Carne.fotografia_id == f.id).first()
    if vinculado:
        raise_err("ERR_FOTO_VINCULADA", "La foto está vinculada a un carné", 409)
    await _verificar_derecho_foto(db, f.titular_id)
    data = await file.read()
    # Se guarda como foto NUEVA (nueva fila + nuevo archivo) y luego se
    # borra la anterior: así nunca queda un titular sin foto si la nueva
    # falla la validación.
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
    """Body de POST /fotografias/{fid}/confirmacion: exige presente=true
    porque la confirmación es presencial (RN-05)."""
    presente: bool = False


@router.post("/fotografias/{fid}/confirmacion")
async def confirmar_foto(fid: int, body: ConfirmacionIn, request: Request,
                         actor: Actor = Depends(exigir_staff), db: Session = Depends(get_db)):
    """Solo staff confirma; exige presente=true (presencial).

    La confirmación marca la foto como oficial: estado=CONFIRMADA, queda
    como la única es_activa del titular, registra quién/cuándo, y si nació
    de una cita la marca ATENDIDA (el servicio se prestó).
    """
    if not body.presente:
        raise_err("ERR_PRESENCIA_REQUERIDA", "La confirmación presencial exige presente=true", 422)
    f = db.query(Fotografia).filter(Fotografia.id == fid).first()
    if not f:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "Foto no encontrada", 404)
    if f.estado == "CONFIRMADA":
        raise_err("ERR_SOLICITUD_INVALIDA", "La foto ya está confirmada", 409)
    # desactivar otras activas del titular
    # La confirmada será la única activa: cualquier otra es_activa del mismo
    # titular pasa a False (queda como historial, no se borra).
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
        # Si la foto vino de una toma presencial con cita, esa cita se marca
        # ATENDIDA — el servicio se prestó. Solo si sigue CONFIRMADA (no se
        # cancela entre la foto y la confirmación).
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
    """Borra una foto y su archivo (RN-10: solo si ningún carné la referencia).

    Devuelve 204 sin cuerpo. El cascade de la relación ORM elimina también
    la fila de fotografia_archivos (el binario).
    """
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
    """Código ^[A-Z]{2}[0-9]{5}$ único (ck_carne_codigo).

    Genera 2 letras mayúsculas + 5 dígitos aleatorios criptográficos; si el
    código ya existe en carnes reintenta (hasta 50 veces — con ~26²·10⁵
    combinaciones el choque es despreciable).
    """
    for _ in range(50):
        pref = "".join(secrets.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(2))
        cod = f"{pref}{secrets.randbelow(100000):05d}"
        if not db.query(Carne).filter(Carne.codigo == cod).first():
            return cod
    raise_err("ERR_SOLICITUD_INVALIDA", "No se pudo generar el código", 500)


class CarneIn(BaseModel):
    """Body de POST /carnes: emisión o renovación de carné.

    ``idempotency_key`` es un UUID que genera el cliente por intento de
    emisión: si reintenta con la misma clave, recibe el carné ya creado sin
    duplicar (AJ-19) — clave contra dobles clics y timeouts de red.
    """
    titular_id: int
    fotografia_id: int
    tipo_tramite: str = "EMISION"
    idempotency_key: uuid.UUID | None = None
    # Emisión presencial: el staff debe declarar presente=true (RN-05); un
    # false explícito se rechaza 422 igual que en la confirmación de fotos.
    presente: bool | None = None


def _derecho(tipo_tramite: str, tipo_titular: str) -> Decimal:
    """Arancel del trámite según RN-06/RN-22.

    EMISION → arancel_primera_emision (0.00 por defecto: el primer carné es
    gratis). RENOVACION → 3.00 si el titular es ESTUDIANTE, 5.00 si es
    DOCENTE/EMPLEADO. Los valores vienen de configuración, no hardcodeados.
    """
    if tipo_tramite == "EMISION":
        return settings.arancel_primera_emision
    if tipo_titular == "ESTUDIANTE":
        return settings.arancel_renovacion_estudiante
    return settings.arancel_renovacion_docente_empleado


async def _verificar_requisitos(db: Session, t: Titular, actor: Actor,
                                tipo_tramite: str) -> Fotografia:
    """Solvencia Colecturía + Biblioteca + foto confirmada (RN-08, EF-10/11).

    Es el corazón de la emisión: antes de gastar un carné se exige que el
    titular esté solvente en ambos sistemas externos y tenga una foto
    CONFIRMADA activa. Devuelve la foto válida para usar en el carné.
    """
    # INT-01: solvencia de matrícula/mensualidades en Colecturía — si debe,
    # no se puede emitir ni renovar carné (debe regularizar primero).
    solv = await externals.solvencia_colecturia(t.identificador, t.tipo, tipo_tramite)
    if not solv.get("solvente"):
        raise_err("ERR_INSOLVENCIA_COLECTURIA", "Deuda pendiente en Colecturía", 422)
    # INT-02: multas de biblioteca — mismo criterio de bloqueo.
    mult = await externals.multas_biblioteca(t.identificador)
    if not mult.get("solvente"):
        raise_err("ERR_MULTAS_BIBLIOTECA", "Multas pendientes en Biblioteca", 422)
    # La foto del carné debe ser la activa y CONFIRMADA (RN-05/RN-10): una
    # CARGADA aún no revisada por el staff no sirve para un documento oficial.
    fid = _foto_actual_id(db, t.id)
    f = db.query(Fotografia).filter(Fotografia.id == fid).first() if fid else None
    if not f or f.estado != "CONFIRMADA" or not f.es_activa:
        raise_err("ERR_FOTO_SIN_CONFIRMAR", "Se requiere una foto confirmada activa", 422)
    return f


def _foto_actual_id(db: Session, titular_id: int) -> int | None:
    """Id de la foto CONFIRMADA y activa del titular, o None si no tiene."""
    f = db.query(Fotografia).filter(Fotografia.titular_id == titular_id,
                                    Fotografia.es_activa.is_(True),
                                    Fotografia.estado == "CONFIRMADA").first()
    return f.id if f else None


async def _verificar_derecho_foto(db: Session, titular_id: int) -> None:
    """RN-09: cargar/sustituir foto en un titular con carné EMITIDO exige
    solvencia del derecho de carné (RENOVACION) en Colecturía; la primera
    emisión no tiene restricción financiera. Sin carné vigente → no aplica.
    """
    if not db.query(Carne.id).filter(Carne.titular_id == titular_id,
                                     Carne.estado == "EMITIDO").first():
        return
    t = db.query(Titular).filter(Titular.id == titular_id).first()
    if not t:
        return
    solv = await externals.solvencia_colecturia(t.identificador, t.tipo, "RENOVACION")
    if not solv.get("solvente"):
        raise_err("ERR_INSOLVENCIA_COLECTURIA",
                  "Deuda del derecho de carné pendiente en Colecturía", 422)


@router.post("/carnes", status_code=201)
async def emitir_carne(body: CarneIn, request: Request, actor: Actor = Depends(exigir_staff),
                       db: Session = Depends(get_db)):
    """Emisión de carné con idempotencia (AJ-19) y un solo EMITIDO por titular.

    Flujo: idempotencia → validar titular/tipo_tramite → verificar requisitos
    (solvencia + foto) → si hay EMITIDO previo y es renovación, anularlo →
    generar código único → crear carné con QR firmado → marcar el viejo
    SUSTITUIDO → bitácora → commit.
    """
    # Idempotencia primero: si el cliente reintenta con la misma key, se
    # devuelve el carné ya emitido sin volver a validar ni duplicar (AJ-19).
    if body.idempotency_key:
        prev = db.query(Carne).filter(Carne.idempotency_key == body.idempotency_key).first()
        if prev:
            # Reintento idempotente: el recurso YA existe → 200, no 201
            # (AJ-19: el replay no crea nada nuevo).
            return JSONResponse(status_code=200, content=_carne_json(prev, db))
    _fallo_fotos(request)
    t = db.query(Titular).filter(Titular.id == body.titular_id).first()
    if not t:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "Titular no encontrado", 404)
    if t.estado != "ACTIVO":
        raise_err("ERR_TITULAR_INACTIVO", "El titular está inactivo", 409)
    if body.tipo_tramite not in ("EMISION", "RENOVACION"):
        raise_err("ERR_SOLICITUD_INVALIDA", "tipo_tramite debe ser EMISION o RENOVACION", 400)
    if body.presente is False:
        # La emisión es un trámite presencial: presente=false explícito es
        # un intento de emisión remota → 422 (RN-05).
        raise_err("ERR_PRESENCIA_REQUERIDA", "La emisión exige atención presencial", 422)
    if t.tipo == "ESTUDIANTE":
        # RN-02/EF-13: un estudiante sin fila de datos académicos (o con la
        # calidad sin registrar) no puede recibir carné — el documento
        # necesita su calidad académica.
        d = db.query(DatosAcademicos).filter(DatosAcademicos.titular_id == t.id).first()
        if not d or d.calidad is None:
            raise_err("ERR_DATOS_ACADEMICOS_INCOMPLETOS",
                      "El estudiante no tiene datos académicos completos", 422)
    # Requisitos externos (solvencia + multas) y foto confirmada — todo en
    # uno para que la emisión falle rápido si falta algo.
    foto = await _verificar_requisitos(db, t, actor, body.tipo_tramite)
    # La foto_id del body debe ser LA foto activa confirmada: evita que el
    # cliente pida emitir con una foto vieja o de otro titular.
    if foto.id != body.fotografia_id:
        raise_err("ERR_SOLICITUD_INVALIDA", "La fotografía indicada no es la activa confirmada", 400)
    # Si ya hay un carné EMITIDO: EMISION es error (ya tiene); RENOVACION
    # procede anulando el viejo para liberar el cupo único parcial.
    emitido = db.query(Carne).filter(Carne.titular_id == t.id, Carne.estado == "EMITIDO").first()
    if emitido:
        if body.tipo_tramite == "EMISION":
            raise_err("ERR_CARNE_YA_EMITIDO", "El titular ya tiene un carné emitido", 409)
        # renovación atómica: ANULADO libera el cupo EMITIDO; tras insertar el
        # nuevo se marca SUSTITUIDO con sustituido_por (ck_carne_sustitucion).
        emitido.estado = "ANULADO"
        db.flush()
    codigo = _generar_codigo(db)
    # Vigencia = hoy + carne_vigencia_dias (config, 365 por defecto); el QR
    # se firma con los datos del carné para verificación offline (AJ-18).
    venc = date.today() + timedelta(days=settings.carne_vigencia_dias)
    qr = util.qr_payload(codigo, t.nombre_completo, t.tipo, venc)
    c = Carne(codigo=codigo, titular_id=t.id, fotografia_id=foto.id,
              tipo_tramite=body.tipo_tramite, estado="EMITIDO", idempotency_key=body.idempotency_key,
              fecha_vencimiento=venc, monto_derecho=_derecho(body.tipo_tramite, t.tipo),
              datos_qr=qr, emitido_por=actor.cuenta_id, ip_origen=_ip(request))
    db.add(c)
    db.flush()
    if emitido:
        # El carné viejo pasa a SUSTITUIDO apuntando al nuevo — trazabilidad
        # de la renovación (ck_carne_sustitucion exige sustituido_por NOT NULL).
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
    """Consulta un carné por código: staff cualquiera; usuario solo el suyo."""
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
    """Datos para la vista de impresión del carné (staff): añade la URL de
    la foto para incrustarla en el documento imprimible."""
    c = db.query(Carne).filter(Carne.codigo == codigo).first()
    if not c:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "Carné no encontrado", 404)
    return {**_carne_json(c, db),
            "foto_url": f"/api/v1/fotografias/{c.fotografia_id}/contenido"}


@router.get("/carnes/{codigo}/verificacion")
async def verificar_carne(codigo: str, actor: Actor = Depends(cualquiera_auth),
                          db: Session = Depends(get_db)):
    """Verificación del QR del carné (INT-12): autenticada, con datos del titular.

    A diferencia de lo que sugería el primer diseño, la consulta exige un
    actor autenticado (usuario o servicio): el validador de biblioteca usa
    su credencial de servicio y la PWA del titular la suya. Los servicios
    distintos de Biblioteca no tienen permiso sobre esta ficha (RN-21).
    Devuelve la validez del carné más los datos mínimos del titular.
    """
    if actor.kind == "servicio" and "BIBLIOTECA" not in actor.servicio_nombre.upper():
        raise_err("ERR_ACCESO_DENEGADO", "Este servicio no puede verificar carnés", 403)
    c = db.query(Carne).filter(Carne.codigo == codigo).first()
    if not c:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "Carné no encontrado", 404)
    hoy = date.today()
    # Vigente = EMITIDO y no vencido (fecha_vencimiento >= hoy). Los estados
    # SUSTITUIDO/ANULADO nunca son vigentes aunque la fecha sea futura.
    t = db.query(Titular).filter(Titular.id == c.titular_id).first()
    # Un titular INACTIVO invalida el carné aunque el documento siga EMITIDO:
    # la institución da de baja al titular y su carné deja de servir.
    vigente = (c.estado == "EMITIDO" and c.fecha_vencimiento is not None
               and c.fecha_vencimiento >= hoy and t is not None and t.estado == "ACTIVO")
    return {"codigo": c.codigo, "estado": c.estado, "vigente": vigente,
            "fecha_emision": c.fecha_emision.date().isoformat() if c.fecha_emision else None,
            "fecha_vencimiento": c.fecha_vencimiento.isoformat() if c.fecha_vencimiento else None,
            "datos_qr": c.datos_qr,
            "titular": ({"nombre_completo": t.nombre_completo, "identificador": t.identificador,
                         "tipo": t.tipo, "estado": t.estado} if t else None),
            "foto_url": f"/api/v1/fotografias/{c.fotografia_id}/contenido"}


@router.get("/titulares/{tid}/carne")
async def carne_del_titular(tid: int, actor: Actor = Depends(usuario_actual), db: Session = Depends(get_db)):
    """Carné EMITIDO vigente del titular (propio para usuario, cualquiera para staff)."""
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
    """Body de POST /cartas-egresado: emisión de carta de egresado.

    Misma idempotencia que el carné: ``idempotency_key`` UUID por intento
    del cliente para reintentos seguros (AJ-19).
    """
    titular_id: int
    idempotency_key: uuid.UUID | None = None


def _carta_json(c: CartaEgresado) -> dict:
    """Serializa una carta de egresado a JSON."""
    return {"id": c.id, "numero": c.numero, "titular_id": c.titular_id,
            "calidad_al_emitir": c.calidad_al_emitir, "cum_al_emitir": float(c.cum_al_emitir),
            "fecha_emision": c.fecha_emision.isoformat() if c.fecha_emision else None}


@router.post("/cartas-egresado", status_code=201)
async def emitir_carta(body: CartaIn, request: Request, actor: Actor = Depends(exigir_staff),
                       db: Session = Depends(get_db)):
    """Carta de egresado: solo EGRESADO, CUM>=7.0, una vigente por titular (uq)."""
    # Idempotencia primero (AJ-19): misma key → devuelve la carta ya emitida.
    if body.idempotency_key:
        prev = db.query(CartaEgresado).filter(CartaEgresado.idempotency_key == body.idempotency_key).first()
        if prev:
            return JSONResponse(status_code=200, content=_carta_json(prev))
    t = db.query(Titular).filter(Titular.id == body.titular_id).first()
    if not t:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "Titular no encontrado", 404)
    if t.estado != "ACTIVO":
        raise_err("ERR_TITULAR_INACTIVO", "El titular está inactivo", 409)
    # RN-18 + EF-13: primero se exige que los datos académicos EXISTAN y
    # estén completos (fila presente, calidad/CUM/finalización registrados);
    # después se evalúan los requisitos de la carta (egresado, finalizada,
    # CUM en rango). Un campo NULL es "incompleto" (422 INCOMPLETOS), no un
    # incumplimiento del requisito (422 REQUISITOS).
    d = db.query(DatosAcademicos).filter(DatosAcademicos.titular_id == t.id).first()
    if not d or d.calidad is None or d.cum is None or d.carrera_finalizada is None:
        raise_err("ERR_DATOS_ACADEMICOS_INCOMPLETOS",
                  "Faltan datos académicos exigidos por el trámite", 422)
    if d.calidad != "EGRESADO" or not d.carrera_finalizada \
            or d.cum < Decimal("7.0") or d.cum > Decimal("10.0"):
        raise_err("ERR_REQUISITOS_CARTA_NO_CUMPLIDOS",
                  "Solo para egresados con carrera finalizada y CUM entre 7.0 y 10.0", 422)
    # RF-17: solvencia de matrícula/mensualidades (Colecturía) y multas (Biblioteca)
    solv = await externals.solvencia_colecturia(t.identificador, t.tipo, "CARTA")
    if not solv.get("solvente"):
        raise_err("ERR_INSOLVENCIA_COLECTURIA", "Deuda pendiente en Colecturía", 422)
    mult = await externals.multas_biblioteca(t.identificador)
    if not mult.get("solvente"):
        raise_err("ERR_MULTAS_BIBLIOTECA", "Multas pendientes en Biblioteca", 422)
    # Una sola carta por titular (uq_carta_titular): las cartas son
    # append-only y no expiran, así que "ya tiene una" es definitivo.
    if db.query(CartaEgresado).filter(CartaEgresado.titular_id == t.id).first():
        raise_err("ERR_SOLICITUD_INVALIDA", "El titular ya tiene una carta de egresado", 409)
    # Número correlativo de la secuencia ('CE-' + 8 dígitos) — lo genera el
    # DEFAULT de la columna en BD; aquí se asigna explícito para el retorno.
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
    """Consulta una carta por número: incluye nombre e identificador del titular."""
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
    """Representación imprimible (HTML simple) de la carta.

    Devuelve un HTML autocontenido con los datos del documento — el usuario
    puede imprimirlo o guardarlo como PDF desde el navegador. Mismo control
    de propiedad que el resto de endpoints de documentos.
    """
    c = db.query(CartaEgresado).filter(CartaEgresado.numero == numero).first()
    if not c:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "Carta no encontrada", 404)
    if not actor.es_staff and c.titular_id != titular_del_actor(actor, db).id:
        raise_err("ERR_ACCESO_DENEGADO", "Solo tu propia carta", 403)
    t = db.query(Titular).filter(Titular.id == c.titular_id).first()
    # HTML mínimo con estilo serif centrado: es un documento formal, no una
    # vista de la app — por eso no usa los estilos del frontend.
    html = f"""<!doctype html><html><head><meta charset="utf-8"><title>Carta {c.numero}</title>
<style>body{{font-family:serif;max-width:700px;margin:2em auto}}</style></head><body>
<h2>Universidad de El Salvador — Carné Institucional</h2>
<p>Carta de egresado N.º <b>{c.numero}</b></p>
<p>Se hace constar que <b>{t.nombre_completo if t else ''}</b>
(identificador {t.identificador if t else ''}) ha egresado con calidad
<b>{c.calidad_al_emitir}</b> y CUM <b>{c.cum_al_emitir}</b>.</p>
<p>Emitida el {c.fecha_emision.date().isoformat() if c.fecha_emision else ''}.</p>
</body></html>"""
    return Response(content=html, media_type="text/html")
