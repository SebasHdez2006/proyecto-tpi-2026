"""Modelos SQLAlchemy de las doce tablas (schema_v2.sql).

Cada clase mapea 1:1 una tabla del DDL canónico (``database/schema/
schema_v2.sql``). Las convenciones del esquema que el modelo refleja:

- ``BIGINT GENERATED ALWAYS AS IDENTITY`` para PKs → ``BigInteger``.
- Campos de auditoría repetidos (``creado_en``, ``modificado_en``,
  ``ip_origen``, ``*_por``): registran quién y desde dónde se hizo cada
  cambio (RF-13).
- Los CHECK del DDL (dominios de ``tipo``, ``estado``, ``calidad``...) no se
  redeclaran aquí: el modelo confía en la BD; los routers validan antes
  para devolver 422 controlados en vez de IntegrityError 500.
- ``ON DELETE`` del DDL se refleja en ``ForeignKey(ondelete=...)`` solo
  donde el modelo lo necesita para relationships; el resto lo garantiza
  Postgres.
"""
import uuid
from datetime import date, datetime, time
from decimal import Decimal

from sqlalchemy import (BigInteger, Boolean, CHAR, Date, DateTime, ForeignKey,
                        Integer, LargeBinary, Numeric, String, Text,
                        Time, UniqueConstraint, func, text)
from sqlalchemy.dialects.postgresql import INET, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Titular(Base):
    """Persona registrada en el sistema: estudiante, docente o empleado (CU-03).

    Es la entidad central: cuentas, datos académicos, fotos, carnés, cartas
    y citas cuelgan de ella. Los códigos de adscripción (facultad/carrera)
    son referencias al catálogo oficial externo (INT-07, RN-24); la columna
    escuela_codigo solo se conserva para compatibilidad con datos históricos.
    La API guarda códigos, nunca duplica el catálogo.
    """
    __tablename__ = "titulares"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    # Identificador institucional único (DUI/NIT según país); UNIQUE en BD.
    identificador: Mapped[str] = mapped_column(String(20), unique=True)
    tipo: Mapped[str] = mapped_column(String(20))  # ESTUDIANTE|DOCENTE|EMPLEADO
    estado: Mapped[str] = mapped_column(String(20), default="ACTIVO")  # ACTIVO|INACTIVO
    nombre_completo: Mapped[str] = mapped_column(String(150))
    fecha_nacimiento: Mapped[date | None] = mapped_column(Date)
    telefono: Mapped[str | None] = mapped_column(String(30))   # RN-19: contacto editable por el titular
    correo: Mapped[str | None] = mapped_column(String(150))    # RN-19
    direccion: Mapped[str | None] = mapped_column(String(200)) # RN-19
    facultad_codigo: Mapped[str] = mapped_column(String(20))   # catálogo externo INT-07 (RN-24)
    escuela_codigo: Mapped[str | None] = mapped_column(String(20))  # legado; catálogo oficial sin escuela
    carrera_codigo: Mapped[str | None] = mapped_column(String(20))  # catálogo externo INT-07 (RN-24)
    tipo_carta: Mapped[str] = mapped_column(String(20))        # NUEVO_INGRESO|CONTRATACION
    carta_referencia: Mapped[str] = mapped_column(String(50))  # número de la carta de respaldo (RN-03/RN-04)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # FK circular a cuentas: se declara sin ForeignKey aquí y el DDL la crea
    # al final (titulares ↔ cuentas); en el modelo basta el tipo BIGINT.
    creado_por: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("cuentas.id"))
    modificado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    modificado_por: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("cuentas.id"))
    # INET: PostgreSQL guarda la IP real del cliente como tipo de red.
    ip_origen: Mapped[str | None] = mapped_column(INET)


class Cuenta(Base):
    """Enlace entre la identidad externa (OIDC ``issuer`` + ``sub``) y el titular (INT-04).

    El rol RBAC de la persona vive aquí (RF-01): define qué endpoints puede
    usar vía las dependencias ``exigir_*`` de deps.py. ``titular_id`` es NULL
    solo para personal sin expediente (ENCARGADO/ADMINISTRADOR, AJ-09).
    """
    __tablename__ = "cuentas"
    __table_args__ = (UniqueConstraint("issuer", "sub", name="uq_cuentas_issuer_sub"),)
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    # La identidad OIDC se resuelve por el par emisor + sub.
    issuer: Mapped[str] = mapped_column(String(512), default="LOCAL",
                                        server_default=text("'LOCAL'"))
    sub: Mapped[str] = mapped_column(String(255))
    # UNIQUE: un titular tiene a lo sumo una cuenta (1:1); NULL para staff.
    titular_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("titulares.id"), unique=True)
    # ESTUDIANTE|DOCENTE|EMPLEADO|ENCARGADO|ADMINISTRADOR (RF-01, RN-13)
    rol: Mapped[str] = mapped_column(String(20))
    activa: Mapped[bool] = mapped_column(Boolean, default=True)  # baja lógica (INT-06)
    ultimo_acceso_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    modificado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ip_origen: Mapped[str | None] = mapped_column(INET)


class ClienteServicio(Base):
    """Cliente de servicio autorizado a consumir las APIs ofrecidas (RN-21).

    INT-03 (Colecturía), INT-05 (Proceso de grado) e INT-08 (Biblioteca)
    consultan datos a través de estos endpoints con una api_key por servicio.
    ``credencial_hash`` guarda el Argon2id del secreto — nunca texto plano.
    """
    __tablename__ = "clientes_servicio"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(30), unique=True)  # COLECTURIA|BIBLIOTECA|PROCESO_GRADO
    credencial_hash: Mapped[str] = mapped_column(String(255))
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    modificado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class DatosAcademicos(Base):
    """Datos académicos 1:1 del titular ESTUDIANTE (RN-02, RN-04, RN-17, RN-18).

    PK = titular_id (relación 1:1 con titulares). Un trigger en BD
    (``tg_datos_academicos_estudiante``) impide filas para docentes/empleados.
    Alimenta la carta de egresado (CUM ≥ 7.0, calidad EGRESADO) y la cuota
    mensual que consulta Colecturía vía INT-03.
    """
    __tablename__ = "datos_academicos"
    titular_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("titulares.id"), primary_key=True)
    # ESTUDIANTE|EGRESADO|GRADUADO (RN-02); EGRESADO/GRADUADO habilitan la carta.
    calidad: Mapped[str] = mapped_column(String(20), default="ESTUDIANTE")
    # CUM 0.0–10.0; NULL = no registrado (EF-13).
    cum: Mapped[Decimal | None] = mapped_column(Numeric(3, 1))
    # RN-18: true cuando terminó la carrera; NULL = no registrado (EF-13).
    carrera_finalizada: Mapped[bool | None] = mapped_column(Boolean)
    # RN-04: valor de la cuota mensual de la carta de nuevo ingreso.
    cuota_mensual: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    modificado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    modificado_por: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("cuentas.id"))
    ip_origen: Mapped[str | None] = mapped_column(INET)


class FranjaAtencion(Base):
    """Franja horaria de atención fotográfica con cupo limitado (RN-15, CU-12).

    El staff agenda franjas; los titulares reservan cupos. La invariante
    ``0 <= cupos_ocupados <= cupo_max`` la garantiza un CHECK en BD y el
    incremento/descremento transaccional de los endpoints de citas.
    """
    __tablename__ = "franjas_atencion"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    fecha: Mapped[date] = mapped_column(Date)
    hora_inicio: Mapped[time] = mapped_column(Time)
    hora_fin: Mapped[time] = mapped_column(Time)
    cupo_max: Mapped[int] = mapped_column(Integer)
    cupos_ocupados: Mapped[int] = mapped_column(Integer, default=0)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)  # franjas apagables sin borrarlas
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # UNIQUE (fecha, hora_inicio): no puede haber dos franjas a la misma hora.
    __table_args__ = (UniqueConstraint("fecha", "hora_inicio", name="uq_franja"),)


class CitaFoto(Base):
    """Cita de atención fotográfica de un titular en una franja (CU-12).

    Estados: CONFIRMADA (vigente, bloquea nuevas reservas — índice único
    parcial), ATENDIDA (se prestó el servicio), CANCELADA (el titular o staff
    la anuló) y NO_ASISTIO (la franja pasó sin atención). El ``comprobante``
    es el número que el titular presenta en ventanilla.
    """
    __tablename__ = "citas_foto"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    titular_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("titulares.id"))
    franja_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("franjas_atencion.id"))
    estado: Mapped[str] = mapped_column(String(20), default="CONFIRMADA")
    # 'CIT-' + correlativo de secuencia; UNIQUE para verificación en ventanilla.
    comprobante: Mapped[str] = mapped_column(String(20), unique=True)
    solicitada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    atendida_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    creada_por: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("cuentas.id"))
    ip_origen: Mapped[str | None] = mapped_column(INET)


class Fotografia(Base):
    """Metadatos de la fotografía del titular; el binario vive en FotografiaArchivo.

    Ciclo de vida: CARGADA (subida, pendiente de revisión presencial) →
    CONFIRMADA (validada por staff, RN-05). ``es_activa`` marca la foto
    vigente del titular — la BD garantiza a lo sumo una por índice parcial;
    las demás quedan como historial (reemplazos, recargas).
    """
    __tablename__ = "fotografias"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    titular_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("titulares.id"))
    formato: Mapped[str] = mapped_column(String(10))   # JPG|PNG (RN-14)
    tamano_bytes: Mapped[int] = mapped_column(BigInteger)  # RN-14: tope físico en CHECK
    # CARGA_PREVIA (el titular sube desde la PWA) | TOMA_PRESENCIAL (staff en ventanilla, RN-05)
    origen: Mapped[str] = mapped_column(String(20))
    estado: Mapped[str] = mapped_column(String(20), default="CARGADA")  # CARGADA|CONFIRMADA
    es_activa: Mapped[bool] = mapped_column(Boolean, default=True)
    # Toma presencial asociada: la foto de una cita queda ligada a ella.
    cita_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("citas_foto.id"))
    subida_por: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("cuentas.id"))
    confirmada_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    confirmada_por: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("cuentas.id"))
    ip_origen: Mapped[str | None] = mapped_column(INET)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    modificado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    modificado_por: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("cuentas.id"))
    # Relación 1:1 con el binario; cascade delete-orphan + passive_deletes
    # replican el ON DELETE CASCADE del DDL a nivel ORM.
    archivo: Mapped["FotografiaArchivo"] = relationship(back_populates="foto", uselist=False,
                                                        cascade="all, delete-orphan",
                                                        passive_deletes=True)


class FotografiaArchivo(Base):
    """Contenido binario de una fotografía (BYTEA) + checksum SHA-256.

    Decisión de diseño del equipo: las fotos viven en la misma BD (sin
    MinIO/S3); el EF-10 «almacén de fotos no disponible» se simula con una
    falla controlada. La PK es la FK a fotografias (1:1).
    """
    __tablename__ = "fotografia_archivos"
    fotografia_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("fotografias.id", ondelete="CASCADE"), primary_key=True)
    contenido: Mapped[bytes] = mapped_column(LargeBinary)
    # CHAR(64): hex del SHA-256 del archivo; permite verificar integridad.
    checksum_sha256: Mapped[str] = mapped_column(CHAR(64))
    foto: Mapped[Fotografia] = relationship(back_populates="archivo")


class Carne(Base):
    """Carné institucional emitido o renovado (CU-02, RF-09, RN-05..RN-12).

    Un titular tiene a lo sumo un carné EMITIDO (índice único parcial): la
    renovación anula el anterior y crea el nuevo en la misma transacción,
    marcando el viejo como SUSTITUIDO con ``sustituido_por``. ``datos_qr``
    guarda el payload QR v1 firmado con HMAC (AJ-18) que se imprime en el
    carné físico y se verifica en ``/carnes/{codigo}/verificacion``.
    """
    __tablename__ = "carnes"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    # Formato carné UES ^[A-Z]{2}[0-9]{5}$ (2 letras + año + correlativo).
    codigo: Mapped[str] = mapped_column(String(10), unique=True)
    titular_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("titulares.id"))
    # La foto confirmada queda vinculada al carné (RN-10/RN-12): no se puede
    # borrar ni reemplazar una foto ya usada en un carné (ON DELETE RESTRICT).
    fotografia_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("fotografias.id"))
    tipo_tramite: Mapped[str] = mapped_column(String(20))  # EMISION|RENOVACION (RN-06)
    # EMITIDO|SUSTITUIDO|ANULADO — el vencimiento se deriva de fecha_vencimiento.
    estado: Mapped[str] = mapped_column(String(20), default="EMITIDO")
    sustituido_por: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("carnes.id"))
    # UUID que el cliente genera por intento de emisión: un reintento con la
    # misma clave devuelve el carné ya creado sin duplicar (AJ-19).
    idempotency_key: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), unique=True)
    fecha_emision: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    fecha_vencimiento: Mapped[date] = mapped_column(Date)  # RN-16/RN-23: vigencia consultable vía INT-08
    # RN-06/RN-22: 0.00 primera emisión; renovación 3.00 (estudiante) o 5.00.
    monto_derecho: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0.00"))
    datos_qr: Mapped[str] = mapped_column(Text)  # contenido QR v1 firmado (RN-12, AJ-18)
    emitido_por: Mapped[int] = mapped_column(BigInteger, ForeignKey("cuentas.id"))
    ip_origen: Mapped[str | None] = mapped_column(INET)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    modificado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    modificado_por: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("cuentas.id"))


class CartaEgresado(Base):
    """Carta de egresado emitida al estudiante (CU-05, RF-17, RN-18).

    Documento de solo adición: nunca se edita ni se elimina. Solo se emite a
    titulares ESTUDIANTE con calidad EGRESADO, carrera finalizada y CUM ≥ 7.0
    (snapshot en ``cum_al_emitir``), y solo si está solvente en Colecturía
    e infraction-free en Biblioteca. Una carta por titular (índice único).
    """
    __tablename__ = "cartas_egresado"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    numero: Mapped[str] = mapped_column(String(30), unique=True)  # 'CE-' + correlativo
    titular_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("titulares.id"))
    calidad_al_emitir: Mapped[str] = mapped_column(String(20))    # siempre EGRESADO (RN-18)
    # Copia del CUM al momento de emitir: si el CUM cambia después, la carta
    # conserva el valor con que se emitió (trazabilidad del documento).
    cum_al_emitir: Mapped[Decimal] = mapped_column(Numeric(3, 1))
    fecha_emision: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    idempotency_key: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), unique=True)
    emitida_por: Mapped[int] = mapped_column(BigInteger, ForeignKey("cuentas.id"))
    ip_origen: Mapped[str | None] = mapped_column(INET)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class BitacoraAuditoria(Base):
    """Bitácora de auditoría append-only (RF-13): quién hizo qué, cuándo y desde dónde.

    Es la tabla más consultada por el rol ADMINISTRADOR (INT-17) y la que
    da trazabilidad a toda operación sensible. Un CHECK garantiza que cada
    evento tenga a lo sumo UN actor (cuenta XOR servicio XOR sistema).
    """
    __tablename__ = "bitacora_auditoria"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    actor_cuenta_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("cuentas.id"))
    actor_servicio_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("clientes_servicio.id"))
    # Nombre del usuario del SO para eventos del instalador (CONFIG_APLICADA).
    actor_sistema: Mapped[str | None] = mapped_column(String(60))
    evento: Mapped[str] = mapped_column(String(50))      # p.ej. CARNE_EMITIDO, CITA_CREADA
    resultado: Mapped[str] = mapped_column(String(10), default="EXITO")  # EXITO|RECHAZO|ERROR
    entidad: Mapped[str | None] = mapped_column(String(40))      # tabla afectada
    entidad_id: Mapped[str | None] = mapped_column(String(40))   # id/código afectado
    # JSONB con resumen del evento; NUNCA debe llevar secretos ni tokens (RNF-10).
    detalle: Mapped[dict | None] = mapped_column(JSONB)
    ip_origen: Mapped[str | None] = mapped_column(INET)
    # UUID del X-Request-Id: correlaciona la bitácora con los logs del nodo.
    request_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))


class ConsumoApi(Base):
    """Registro de consumo HTTP de la API: una fila por petición atendida.

    La escribe el middleware de consumo (``app/main.py``) de forma
    best-effort: si la tabla no existe o la escritura falla, la petición se
    sirve igual — la observabilidad nunca puede tirar abajo la API. Guarda
    quién consume el servicio (``ip_origen``, ``user_agent``), qué pidió
    (``metodo`` + ``ruta`` como plantilla, no la URL con ids) y cómo le fue
    (``status``, ``duracion_ms``). Los healthchecks no se registran.
    """
    __tablename__ = "consumo_api"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # app1/app2/app3 que atendió la petición (settings.node_id).
    node_id: Mapped[str] = mapped_column(String(30))
    metodo: Mapped[str] = mapped_column(String(10))       # GET|POST|PUT|DELETE|...
    # Plantilla de la ruta con parámetros ({id}), no la URL concreta: así las
    # agregaciones del monitor agrupan por endpoint y no por recurso.
    ruta: Mapped[str] = mapped_column(String(200))
    status: Mapped[int] = mapped_column(Integer)
    duracion_ms: Mapped[int | None] = mapped_column(Integer)
    # IP real del cliente (nginx reenvía X-Forwarded-For; uvicorn --proxy-headers).
    ip_origen: Mapped[str | None] = mapped_column(INET)
    user_agent: Mapped[str | None] = mapped_column(String(300))
    # UUID del X-Request-Id: correlaciona con bitácora_auditoria y los logs.
    request_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
