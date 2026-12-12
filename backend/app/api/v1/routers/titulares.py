"""Titulares (INT-10), expediente propio (INT-14) y citas (INT-16).

Endpoints de gestión de personas y su expediente:

- ``/titulares*`` — CRUD de titulares (staff) y vista propia (usuario).
- ``/catalogos/adscripciones`` — proxy del catálogo oficial INT-07 para los
  formularios de alta/edición.
- ``/titulares/{tid}/elegibilidad`` — pre-chequeo consolidado para las
  pantallas de staff (Generar carné / Emitir carta).
- ``/mi-expediente*`` y ``/mi-solvencia`` — vista del propio usuario.
- ``/citas*`` — reserva, consulta y cancelación de citas de foto (INT-16).
"""
import re
import secrets
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import Actor, usuario_actual, exigir_staff, titular_del_actor
from app.core.errors import ApiError, raise_err
from app.db.session import get_db
from app.models.domain import (CartaEgresado, Carne, CitaFoto, Cuenta,
                               DatosAcademicos, Fotografia, FranjaAtencion,
                               Titular)
from app.services import externals, util

# Router del dominio titulares: agrupa los endpoints bajo /api/v1.
router = APIRouter(tags=["titulares"])

# Dominios de valores cerrados (espejan los CHECK del DDL): se validan aquí
# para responder 400/422 controlados en vez de IntegrityError 500.
TIPOS = {"ESTUDIANTE", "DOCENTE", "EMPLEADO"}
TIPOS_CARTA = {"NUEVO_INGRESO", "CONTRATACION"}
# Expresión mínima de correo (algo@algo.algo): el dominio exacto no se
# verifica — la sintaxis básica basta para rechazar basura obvia (RNF).
_CORREO_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _correo_valido(v: str | None) -> str | None:
    """Valida el formato básico de correo; None pasa (campo opcional).

    Se aplica como field_validator en los schemas de titular/contacto: un
    correo mal formado responde 400 ERR_SOLICITUD_INVALIDA por Pydantic.
    """
    if v is not None and not _CORREO_RE.match(v):
        raise ValueError("correo con formato inválido")
    return v
# Campos que el rol USUARIO no puede editar de su propio titular (RN-19/RN-24):
# identidad, tipo, estado y adscripción son administrativos.
CAMPOS_BLOQUEADOS_USUARIO = {"identificador", "tipo", "estado", "facultad_codigo",
                             "escuela_codigo", "carrera_codigo", "tipo_carta", "carta_referencia"}


class TitularIn(BaseModel):
    """Body de POST /titulares: alta completa de un titular (CU-07)."""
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
    # RN-04: cuota mensual inicial del estudiante (solo aplica a ESTUDIANTE;
    # la carta de respaldo la declara — en el diseño viaja dentro de 'carta').
    cuota_mensual: float | None = Field(None, ge=0.0, le=99_999_999.99)

    _val_correo = field_validator("correo")(_correo_valido)


class TitularPatch(BaseModel):
    """Body de PATCH /titulares/{tid}: edición parcial (exclude_unset).

    Todos opcionales: solo se aplican los campos presentes en el JSON —
    un campo ausente no toca la columna, un null explícito la limpia.
    """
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

    _val_correo = field_validator("correo")(_correo_valido)


class ContactoPatch(BaseModel):
    """Body de PATCH /mi-expediente/contacto: solo los 3 campos que el
    titular puede editar de sí mismo (RN-19)."""
    telefono: str | None = Field(None, max_length=30)
    correo: str | None = Field(None, max_length=150)
    direccion: str | None = Field(None, max_length=200)

    _val_correo = field_validator("correo")(_correo_valido)


def _titular_json(t: Titular) -> dict:
    """Serializa un Titular a JSON plano para las respuestas de la API.

    Las fechas/date se convierten a ISO-8601 (o None); el resto de campos
    ya son tipos JSON-nativos (str/int).
    """
    return {"id": t.id, "identificador": t.identificador, "tipo": t.tipo, "estado": t.estado,
            "nombre_completo": t.nombre_completo,
            "fecha_nacimiento": t.fecha_nacimiento.isoformat() if t.fecha_nacimiento else None,
            "telefono": t.telefono, "correo": t.correo, "direccion": t.direccion,
            "facultad_codigo": t.facultad_codigo, "escuela_codigo": t.escuela_codigo,
            "carrera_codigo": t.carrera_codigo, "tipo_carta": t.tipo_carta,
            "carta_referencia": t.carta_referencia}


def _get_titular(db: Session, tid: int) -> Titular:
    """Busca un titular por id y falla con 404 si no existe."""
    t = db.query(Titular).filter(Titular.id == tid).first()
    if not t:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "Titular no encontrado", 404)
    return t


async def _validar_adscripcion(fac: str, esc: str | None, car: str | None) -> None:
    """RN-24: la adscripción debe existir en el catálogo oficial (INT-07).

    Envuelve externals.validar_adscripcion y traduce el False a 422 — la
    adscripción es sintácticamente válida pero no existe en el catálogo.
    """
    if not await externals.validar_adscripcion(fac, esc, car):
        raise_err("ERR_ADSCRIPCION_INVALIDA", "La adscripción no existe en el catálogo", 422)


def _validar_reglas_titular(tipo: str, tipo_carta: str | None, facultad: str | None,
                            escuela: str | None, carrera: str | None) -> None:
    """Espejo de ck_titular_adscripcion + ck_titular_tipo_carta (RN-03/RN-04):
    responder 422 controlado en vez de un IntegrityError 500 de Postgres."""
    # Reglas de negocio del titular (RN-03/RN-04):
    # - facultad siempre obligatoria (es la adscripción raíz).
    # - tipo_carta coherente con tipo: ESTUDIANTE→NUEVO_INGRESO,
    #   DOCENTE/EMPLEADO→CONTRATACION.
    # - El catálogo oficial UES tiene dos niveles: facultad → carrera.
    # - ESTUDIANTE necesita carrera; DOCENTE/EMPLEADO solo facultad.
    # escuela_codigo queda en el contrato únicamente para leer/limpiar datos
    # heredados, pero no se acepta en altas ni en nuevas adscripciones.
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
    if escuela:
        raise_err("ERR_SOLICITUD_INVALIDA",
                  "El catálogo oficial usa dos niveles; escuela_codigo no aplica", 400)
    if tipo == "ESTUDIANTE" and not carrera:
        raise_err("ERR_SOLICITUD_INVALIDA",
                  "Un ESTUDIANTE requiere carrera_codigo", 400)
    if tipo in ("DOCENTE", "EMPLEADO") and carrera:
        raise_err("ERR_SOLICITUD_INVALIDA",
                  f"Un {tipo} no debe tener carrera_codigo", 400)


@router.post("/titulares", status_code=201)
async def crear_titular(body: TitularIn, request: Request, actor: Actor = Depends(exigir_staff),
                        db: Session = Depends(get_db)):
    """Alta de titular (CU-07): valida adscripción en INT-07, inserta titular +
    datos académicos (RN-02) y da de alta la cuenta en el sistema de identidad
    (INT-06). Si el IdP falla no queda titular huérfano: la sesión se revierte
    al no hacer commit (C-06, EF-05)."""
    # Validaciones en orden de costo: primero las locales/baratas (dominio,
    # reglas, duplicado), luego la llamada externa al catálogo (INT-07).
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
    # Se crea el titular con auditoría (creado_por = cuenta del staff,
    # ip_origen = IP del cliente); flush() para tener t.id antes de las FK.
    t = Titular(**body.model_dump(exclude={"cuota_mensual"}), creado_por=actor.cuenta_id,
                ip_origen=request.client.host if request.client else None)
    db.add(t)
    db.flush()
    # RN-02: todo ESTUDIANTE nace con su fila de datos_academicos (aunque sea
    # con valores por defecto); el trigger de BD lo exige.
    if body.tipo == "ESTUDIANTE":
        db.add(DatosAcademicos(titular_id=t.id, calidad="ESTUDIANTE",
                               cuota_mensual=body.cuota_mensual or 0))
    # INT-06: el IdP asigna el `sub`; es idempotente por identificador, así un
    # reintento tras un fallo de commit reconcilia sin duplicar la cuenta.
    sub = await externals.crear_cuenta_identidad(
        identificador=t.identificador, nombre=t.nombre_completo,
        correo=t.correo, rol=body.tipo)
    # La cuenta puede ya existir si el IdP devolvió un sub conocido (reintento
    # idempotente): se reutiliza y se vincula al nuevo titular.
    issuer = settings.auth_issuer if settings.identidad_cuentas_api_url else "LOCAL"
    cuenta = db.query(Cuenta).filter(Cuenta.issuer == issuer, Cuenta.sub == sub).first()
    if cuenta is not None:
        if cuenta.titular_id not in (None, t.id):
            # El sub ya está asignado a OTRO titular: no se puede reasignar —
            # es una inconsistencia del IdP → 503 para reconciliación.
            raise_err("ERR_IDENTIDAD_NO_DISPONIBLE",
                      "El sub devuelto por el sistema de identidad ya está asignado", 503)
        cuenta.titular_id = t.id
        cuenta.rol = body.tipo
        cuenta.activa = True
    else:
        cuenta = Cuenta(issuer=issuer, sub=sub, titular_id=t.id, rol=body.tipo, activa=True,
                        ip_origen=t.ip_origen)
        db.add(cuenta)
    util.bitacora(db, actor, "TITULAR_CREADO", entidad="titulares", entidad_id=t.id,
                  detalle={"identificador": t.identificador, "cuenta_sub": sub},
                  ip=request.client.host if request.client else None)
    # Commit único: titular + datos_academicos + cuenta + bitácora son
    # atómicos — si el IdP falló antes, nada de esto se grabó (no hay
    # titulares huérfanos sin cuenta).
    db.commit()
    return {**_titular_json(t), "datos_academicos": _datos_json(t.id, db)}


def _datos_json(tid: int, db: Session) -> dict | None:
    """Datos académicos del titular en forma JSON (None si no tiene fila)."""
    d = db.query(DatosAcademicos).filter(DatosAcademicos.titular_id == tid).first()
    if not d:
        return None
    return {"calidad": d.calidad,
            "cum": float(d.cum) if d.cum is not None else None,
            "carrera_finalizada": d.carrera_finalizada,
            "cuota_mensual": float(d.cuota_mensual)}


@router.get("/titulares")
async def listar_titulares(actor: Actor = Depends(exigir_staff), db: Session = Depends(get_db),
                           q: str | None = Query(None), estado: str | None = Query(None),
                           pagina: int = Query(1, ge=1), tamano: int = Query(50, ge=1, le=200)):
    """Listado paginado de titulares para el staff (CU-07/FA-3a).

    ``q`` busca por identificador o nombre (ILIKE = case-insensitive);
    ``estado`` filtra ACTIVO/INACTIVO; paginación por offset/limit con
    ``pagina``/``tamano`` (máx 200 por página).
    """
    query = db.query(Titular)
    if q:
        # Búsqueda parcial insensible a mayúsculas en los dos campos que el
        # usuario reconoce: identificador institucional y nombre completo.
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
    """Detalle de un titular: staff ve cualquiera; usuario solo el suyo."""
    t = _get_titular(db, tid)
    if not actor.es_staff:
        # Un usuario no-staff solo puede consultar su propio expediente;
        # titular_del_actor resuelve su titular desde la cuenta autenticada.
        propio = titular_del_actor(actor, db)
        if propio.id != t.id:
            raise_err("ERR_ACCESO_DENEGADO", "Solo puedes ver tu propio expediente", 403)
    return {**_titular_json(t), "datos_academicos": _datos_json(t.id, db)}


@router.patch("/titulares/{tid}")
async def editar_titular(tid: int, body: TitularPatch, request: Request,
                          actor: Actor = Depends(usuario_actual), db: Session = Depends(get_db)):
    """RN-19/RN-24: el Encargado edita todo; el Usuario solo sus campos de contacto."""
    t = _get_titular(db, tid)
    cambios = body.model_dump(exclude_unset=True)
    # Las claves CRUDAS del body: Pydantic descarta en silencio los campos
    # que no están en el schema (p. ej. "cum" o "estado" enviados por un
    # usuario no-staff) — hay que mirar el JSON original para no ignorarlos.
    try:
        crudas = set((await request.json()) or {})
    except Exception:
        crudas = set()
    if not actor.es_staff:
        # Usuario final: solo puede tocar SU titular y solo los campos de
        # contacto (RN-19) — cualquier otra clave, conocida o no, es 403.
        propio = titular_del_actor(actor, db)
        if propio.id != t.id:
            raise_err("ERR_ACCESO_DENEGADO", "Solo puedes editar tu propio expediente", 403)
        bloqueados = crudas - {"telefono", "correo", "direccion"}
        if bloqueados:
            raise_err("ERR_CAMPO_BLOQUEADO",
                      f"Campos no editables: {sorted(bloqueados)}", 403)
    elif "estado" in crudas:
        # El estado solo cambia por /inactivacion (RN-11): un PATCH con
        # "estado" es un intento de bypass del flujo → 400 controlado.
        raise_err("ERR_SOLICITUD_INVALIDA", "El estado no se edita por PATCH", 400)
    # Si el patch toca adscripción o tipo_carta hay que revalidar reglas de
    # negocio (RN-03/RN-04) y el catálogo oficial (RN-24/INT-07) — editar la
    # facultad a una inexistente rompería la integridad referencial lógica.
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
    # exclude_unset: solo los campos presentes en el body se sobreescriben.
    for k, v in cambios.items():
        setattr(t, k, v)
    # Auditoría de la modificación: quién, cuándo (UTC) y desde qué IP.
    t.modificado_en = datetime.now(timezone.utc)
    t.modificado_por = actor.cuenta_id
    t.ip_origen = request.client.host if request.client else None
    # La bitácora guarda QUÉ campos cambiaron (nombres, no valores — los
    # valores pueden ser datos personales que no deben duplicarse en log).
    util.bitacora(db, actor, "TITULAR_EDITADO", entidad="titulares", entidad_id=t.id,
                  detalle={"campos": sorted(cambios)}, ip=t.ip_origen)
    db.commit()
    return _titular_json(t)


@router.post("/titulares/{tid}/inactivacion", status_code=200)
async def inactivar_titular(tid: int, request: Request, actor: Actor = Depends(exigir_staff),
                             db: Session = Depends(get_db)):
    """Baja lógica del titular (estado=INACTIVO) + cuenta desactivada (INT-06).

    La inactivación local es la fuente de verdad: si el IdP falla al dar de
    baja la cuenta remota, el cambio local se conserva y la desincronización
    queda en bitácora ERROR para reconciliación (EF-05).
    """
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
            # La cuenta local ya quedó inactiva; esto solo avisa al IdP.
            # Si lanza ApiError (IdP caído o rechazó) se captura y se marca.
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
    ``?facultad=X&carreras=true`` → carreras directas de la facultad.
    ``escuela`` se conserva como parámetro de compatibilidad de lectura para
    proveedores antiguos, pero no participa en altas nuevas."""
    # Proxy autenticado del catálogo oficial: el frontend lo usa para llenar
    # los selects de adscripción del alta/edición de titulares.
    return await externals.catalogos(facultad=facultad, escuela=escuela,
                                     carreras=carreras)


# ---------- INT-14: mi expediente ----------

# ---------- elegibilidad y datos académicos (pantallas de staff) ----------

CALIDADES = {"ESTUDIANTE", "EGRESADO", "GRADUADO"}


class DatosAcademicosIn(BaseModel):
    """Body de PUT /titulares/{tid}/datos-academicos (CU-03/CA-03.2).

    Todos opcionales: el Encargado actualiza solo lo que cambia (p. ej. subir
    la calidad a EGRESADO o registrar el CUM).
    """
    calidad: str | None = None
    cum: float | None = Field(None, ge=0.0, le=10.0)
    carrera_finalizada: bool | None = None
    # NUMERIC(10,2) en BD: el tope real es 99,999,999.99 — acotarlo aquí da
    # un 400 limpio en vez de un error de overflow de Postgres (500).
    cuota_mensual: float | None = Field(None, ge=0.0, le=99_999_999.99)


async def _externo(fn, *args) -> dict:
    """Envuelve una consulta externa: si el sistema no responde, la pantalla
    muestra 'no disponible' en vez de tumbar todo el pre-check (RN-08)."""
    try:
        # "disponible": True indica que el sistema externo respondió; el
        # resto del dict es la respuesta tal cual (solvente, rubros, ...).
        return {"disponible": True, **await fn(*args)}
    except ApiError:
        # Cualquier ApiError del sistema externo (timeout, 503, config)
        # se traduce a disponible=False: el pre-check sigue funcionando y
        # la pantalla marca ese sistema como caído en vez de fallar.
        return {"disponible": False}


@router.get("/titulares/{tid}/elegibilidad")
async def elegibilidad(tid: int, actor: Actor = Depends(exigir_staff),
                       db: Session = Depends(get_db)):
    """Pre-chequeo para las pantallas 'Generar carné' y 'Emitir carta' (CU-02/CU-05):
    estado del titular, foto, datos académicos, solvencias externas y carnés."""
    t = _get_titular(db, tid)
    # Se traen en paralelo lógico todas las piezas que el staff necesita ver
    # antes de decidir: datos académicos, foto activa, último carné, carta.
    d = db.query(DatosAcademicos).filter(DatosAcademicos.titular_id == tid).first()
    foto = db.query(Fotografia).filter(Fotografia.titular_id == tid,
                                       Fotografia.es_activa.is_(True)) \
        .order_by(Fotografia.id.desc()).first()
    carne = db.query(Carne).filter(Carne.titular_id == tid) \
        .order_by(Carne.id.desc()).first()
    carta = db.query(CartaEgresado).filter(CartaEgresado.titular_id == tid).first()
    # emitido = existe ALGÚN carné EMITIDO (no solo el último): determina si
    # el trámite es EMISION (primera vez) o RENOVACION (ya tiene carné vigente).
    emitido = db.query(Carne.id).filter(Carne.titular_id == tid,
                                        Carne.estado == "EMITIDO").first()
    tramite = "RENOVACION" if emitido else "EMISION"
    # El derecho a pagar depende del trámite y del tipo de titular
    # (RN-06/RN-22): emisión gratis; renovación 3.00 estudiante / 5.00 resto.
    monto = settings.arancel_primera_emision if tramite == "EMISION" else (
        settings.arancel_renovacion_estudiante if t.tipo == "ESTUDIANTE"
        else settings.arancel_renovacion_docente_empleado)
    # Las dos consultas externas van con _externo: si Colecturía o Biblioteca
    # están caídas, el pre-check devuelve disponible=false en vez de 503.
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
        # cuota_mensual es NOT NULL en BD: un null explícito rompería el CHECK
        # de dominio → se rechaza antes con 400.
        raise_err("ERR_SOLICITUD_INVALIDA", "cuota_mensual no puede ser nula", 400)
    # Upsert: si el estudiante no tiene fila de datos_academicos todavía
    # (caso raro porque el alta la crea), se inserta con la cuota del body.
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
    """Expediente del propio usuario (INT-14): sus datos de titular +
    académicos + la lista de campos que puede editar (RN-19)."""
    # titular_del_actor resuelve el titular desde la cuenta del token —
    # el usuario nunca puede pedir el expediente de otro (RN-25).
    t = titular_del_actor(actor, db)
    d = db.query(DatosAcademicos).filter(DatosAcademicos.titular_id == t.id).first()
    return {**_titular_json(t),
            "datos_academicos": ({"calidad": d.calidad,
                                  "cum": float(d.cum) if d.cum is not None else None,
                                  "carrera_finalizada": d.carrera_finalizada,
                                  "cuota_mensual": float(d.cuota_mensual)} if d else None),
            # Campos que la UI puede habilitar para edición propia (RN-19).
            "campos_editables": ["telefono", "correo", "direccion"]}


@router.patch("/mi-expediente/contacto")
async def mi_contacto(body: ContactoPatch, request: Request,
                      actor: Actor = Depends(usuario_actual), db: Session = Depends(get_db)):
    """Edición de contacto propia (RN-19): solo teléfono, correo y dirección.

    A diferencia de PATCH /titulares/{tid}, aquí no hay campos bloqueados que
    verificar porque el schema ContactoPatch solo admite los 3 editables —
    cualquier otro campo en el body es ignorado por Pydantic (extra=ignore).
    """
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
    # El trámite para la consulta de solvencia depende de si ya tiene
    # carné vigente (RENOVACION) o es primera emisión (EMISION).
    emitido = db.query(Carne.id).filter(Carne.titular_id == t.id,
                                        Carne.estado == "EMITIDO").first()
    tramite = "RENOVACION" if emitido else "EMISION"
    solv = await _externo(externals.solvencia_colecturia, t.identificador, t.tipo, tramite)
    mult = await _externo(externals.multas_biblioteca, t.identificador)
    return {"solvencia": solv, "multas": mult}


# ---------- INT-16: citas ----------

def _cita_json(c: CitaFoto) -> dict:
    """Serializa una cita a JSON (fechas en ISO-8601)."""
    return {"id": c.id, "titular_id": c.titular_id, "franja_id": c.franja_id,
            "estado": c.estado, "comprobante": c.comprobante,
            "solicitada_en": c.solicitada_en.isoformat() if c.solicitada_en else None,
            "atendida_en": c.atendida_en.isoformat() if c.atendida_en else None}


@router.get("/citas/franjas")
async def franjas(actor: Actor = Depends(usuario_actual), db: Session = Depends(get_db),
                  fecha: date | None = Query(None)):
    """Franjas de atención disponibles para reservar (CU-12).

    Sin ``fecha`` devuelve las próximas 60 franjas activas desde hoy; con
    ``fecha`` filtra a ese día. Cada item incluye ``disponibles`` calculado
    como cupo_max - cupos_ocupados para que la UI muestre el cupo real.
    """
    q = db.query(FranjaAtencion).filter(FranjaAtencion.activo.is_(True))
    if fecha:
        q = q.filter(FranjaAtencion.fecha == fecha)
    else:
        # Por defecto solo franjas de hoy en adelante — las pasadas no se
        # pueden reservar aunque sigan activas en la tabla.
        q = q.filter(FranjaAtencion.fecha >= date.today())
    rows = q.order_by(FranjaAtencion.fecha, FranjaAtencion.hora_inicio).limit(60).all()
    return {"items": [{"id": f.id, "fecha": f.fecha.isoformat(),
                       "hora_inicio": f.hora_inicio.isoformat(), "hora_fin": f.hora_fin.isoformat(),
                       "cupo_max": f.cupo_max, "cupos_ocupados": f.cupos_ocupados,
                       "disponibles": max(0, f.cupo_max - f.cupos_ocupados)} for f in rows]}


class CitaIn(BaseModel):
    """Body de POST /citas: solo el id de la franja a reservar."""
    franja_id: int


@router.post("/citas", status_code=201)
def crear_cita(body: CitaIn, request: Request, actor: Actor = Depends(usuario_actual),
                     db: Session = Depends(get_db)):
    """Reserva una cita de foto para el titular autenticado (CU-12, RN-15).

    Reglas: titular ACTIVO, a lo sumo una cita CONFIRMADA vigente (AJ-17),
    franja activa y futura con cupo disponible. Las citas CONFIRMADA de
    franjas ya pasadas se cierran como NO_ASISTIO antes de validar — así el
    titular puede reservar una nueva aunque no haya ido a la anterior.
    """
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
        # Marcar como NO_ASISTIO (no CANCELADA): la franja pasó y el titular
        # no se presentó — es un hecho distinto de una cancelación voluntaria.
        c.estado = "NO_ASISTIO"
    if stale:
        db.flush()
    # A lo sumo una cita CONFIRMADA por titular (índice único parcial en BD);
    # el check aquí da el 409 amigable antes de llegar al constraint.
    vigente = db.query(CitaFoto).filter(CitaFoto.titular_id == t.id,
                                        CitaFoto.estado == "CONFIRMADA").first()
    if vigente:
        raise_err("ERR_CITA_DUPLICADA", "Ya tienes una cita vigente", 409)
    f = db.query(FranjaAtencion).filter(FranjaAtencion.id == body.franja_id).with_for_update().first()
    if not f:
        # franja_id inexistente → 404 (el recurso de la ruta no existe);
        # una franja real pero inactiva/pasada → 422 de regla de negocio.
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "La franja no existe", 404)
    if not f.activo or f.fecha < date.today():
        raise_err("ERR_FRANJA_NO_DISPONIBLE", "La franja no está disponible", 422)
    if f.cupos_ocupados >= f.cupo_max:
        raise_err("ERR_SIN_CUPO", "La franja no tiene cupos disponibles", 409)
    # Reserva atómica dentro de la transacción: se incrementa el contador y
    # se inserta la cita; si algo falla después, el rollback libera el cupo.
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
    """Citas del usuario: staff ve las últimas 100 de todos; usuario solo las suyas."""
    if actor.es_staff:
        # El staff necesita ver la cola completa para gestionar la ventanilla.
        rows = db.query(CitaFoto).order_by(CitaFoto.id.desc()).limit(100).all()
    else:
        t = titular_del_actor(actor, db)
        rows = db.query(CitaFoto).filter(CitaFoto.titular_id == t.id).all()
    return {"items": [_cita_json(c) for c in rows]}


@router.delete("/citas/{cid}", status_code=200)
def cancelar_cita(cid: int, request: Request, actor: Actor = Depends(usuario_actual),
                        db: Session = Depends(get_db)):
    """Cancela una cita CONFIRMADA y libera el cupo de la franja.

    Reglas: el usuario solo cancela las suyas (staff cualquiera); solo se
    cancelan citas CONFIRMADA — una ATENDIDA/NO_ASISTIO ya es historia.
    """
    c = db.query(CitaFoto).filter(CitaFoto.id == cid).with_for_update().first()
    if not c:
        raise_err("ERR_RECURSO_NO_ENCONTRADO", "Cita no encontrada", 404)
    if not actor.es_staff:
        # El usuario solo puede cancelar SU cita; se compara titular_id con
        # el titular resuelto de su cuenta (RN-25).
        t = titular_del_actor(actor, db)
        if c.titular_id != t.id:
            raise_err("ERR_ACCESO_DENEGADO", "Solo puedes cancelar tu cita", 403)
    if c.estado != "CONFIRMADA":
        raise_err("ERR_SOLICITUD_INVALIDA", "Solo se cancelan citas confirmadas", 400)
    c.estado = "CANCELADA"
    # Liberar el cupo de la franja: decrementa cupos_ocupados (el CHECK de
    # la tabla impide que quede negativo o supere el máximo).
    f = db.query(FranjaAtencion).filter(FranjaAtencion.id == c.franja_id).with_for_update().first()
    if f and f.cupos_ocupados > 0:
        f.cupos_ocupados -= 1
    util.bitacora(db, actor, "CITA_CANCELADA", entidad="citas_foto", entidad_id=c.id,
                  ip=request.client.host if request.client else None)
    db.commit()
    return _cita_json(c)
