"""Modelos SQLAlchemy de las once tablas (schema_v2.sql)."""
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
    __tablename__ = "titulares"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    identificador: Mapped[str] = mapped_column(String(20), unique=True)
    tipo: Mapped[str] = mapped_column(String(20))
    estado: Mapped[str] = mapped_column(String(20), default="ACTIVO")
    nombre_completo: Mapped[str] = mapped_column(String(150))
    fecha_nacimiento: Mapped[date | None] = mapped_column(Date)
    telefono: Mapped[str | None] = mapped_column(String(30))
    correo: Mapped[str | None] = mapped_column(String(150))
    direccion: Mapped[str | None] = mapped_column(String(200))
    facultad_codigo: Mapped[str] = mapped_column(String(20))
    escuela_codigo: Mapped[str | None] = mapped_column(String(20))
    carrera_codigo: Mapped[str | None] = mapped_column(String(20))
    tipo_carta: Mapped[str] = mapped_column(String(20))
    carta_referencia: Mapped[str] = mapped_column(String(50))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    creado_por: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("cuentas.id"))
    modificado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    modificado_por: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("cuentas.id"))
    ip_origen: Mapped[str | None] = mapped_column(INET)


class Cuenta(Base):
    __tablename__ = "cuentas"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    sub: Mapped[str] = mapped_column(String(255), unique=True)
    titular_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("titulares.id"), unique=True)
    rol: Mapped[str] = mapped_column(String(20))
    activa: Mapped[bool] = mapped_column(Boolean, default=True)
    ultimo_acceso_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    modificado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ip_origen: Mapped[str | None] = mapped_column(INET)


class ClienteServicio(Base):
    __tablename__ = "clientes_servicio"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(30), unique=True)
    credencial_hash: Mapped[str] = mapped_column(String(255))
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    modificado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class DatosAcademicos(Base):
    __tablename__ = "datos_academicos"
    titular_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("titulares.id"), primary_key=True)
    calidad: Mapped[str] = mapped_column(String(20), default="ESTUDIANTE")
    cum: Mapped[Decimal | None] = mapped_column(Numeric(3, 1))
    carrera_finalizada: Mapped[bool | None] = mapped_column(Boolean)
    cuota_mensual: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    modificado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    modificado_por: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("cuentas.id"))
    ip_origen: Mapped[str | None] = mapped_column(INET)


class FranjaAtencion(Base):
    __tablename__ = "franjas_atencion"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    fecha: Mapped[date] = mapped_column(Date)
    hora_inicio: Mapped[time] = mapped_column(Time)
    hora_fin: Mapped[time] = mapped_column(Time)
    cupo_max: Mapped[int] = mapped_column(Integer)
    cupos_ocupados: Mapped[int] = mapped_column(Integer, default=0)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (UniqueConstraint("fecha", "hora_inicio", name="uq_franja"),)


class CitaFoto(Base):
    __tablename__ = "citas_foto"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    titular_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("titulares.id"))
    franja_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("franjas_atencion.id"))
    estado: Mapped[str] = mapped_column(String(20), default="CONFIRMADA")
    comprobante: Mapped[str] = mapped_column(String(20), unique=True)
    solicitada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    atendida_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    creada_por: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("cuentas.id"))
    ip_origen: Mapped[str | None] = mapped_column(INET)


class Fotografia(Base):
    __tablename__ = "fotografias"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    titular_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("titulares.id"))
    formato: Mapped[str] = mapped_column(String(10))
    tamano_bytes: Mapped[int] = mapped_column(BigInteger)
    origen: Mapped[str] = mapped_column(String(20))
    estado: Mapped[str] = mapped_column(String(20), default="CARGADA")
    es_activa: Mapped[bool] = mapped_column(Boolean, default=True)
    cita_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("citas_foto.id"))
    subida_por: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("cuentas.id"))
    confirmada_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    confirmada_por: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("cuentas.id"))
    ip_origen: Mapped[str | None] = mapped_column(INET)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    modificado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    modificado_por: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("cuentas.id"))
    archivo: Mapped["FotografiaArchivo"] = relationship(back_populates="foto", uselist=False,
                                                        cascade="all, delete-orphan",
                                                        passive_deletes=True)


class FotografiaArchivo(Base):
    __tablename__ = "fotografia_archivos"
    fotografia_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("fotografias.id", ondelete="CASCADE"), primary_key=True)
    contenido: Mapped[bytes] = mapped_column(LargeBinary)
    checksum_sha256: Mapped[str] = mapped_column(CHAR(64))
    foto: Mapped[Fotografia] = relationship(back_populates="archivo")


class Carne(Base):
    __tablename__ = "carnes"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    codigo: Mapped[str] = mapped_column(String(10), unique=True)
    titular_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("titulares.id"))
    fotografia_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("fotografias.id"))
    tipo_tramite: Mapped[str] = mapped_column(String(20))
    estado: Mapped[str] = mapped_column(String(20), default="EMITIDO")
    sustituido_por: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("carnes.id"))
    idempotency_key: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), unique=True)
    fecha_emision: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    fecha_vencimiento: Mapped[date] = mapped_column(Date)
    monto_derecho: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0.00"))
    datos_qr: Mapped[str] = mapped_column(Text)
    emitido_por: Mapped[int] = mapped_column(BigInteger, ForeignKey("cuentas.id"))
    ip_origen: Mapped[str | None] = mapped_column(INET)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    modificado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    modificado_por: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("cuentas.id"))


class CartaEgresado(Base):
    __tablename__ = "cartas_egresado"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    numero: Mapped[str] = mapped_column(String(30), unique=True)
    titular_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("titulares.id"))
    calidad_al_emitir: Mapped[str] = mapped_column(String(20))
    cum_al_emitir: Mapped[Decimal] = mapped_column(Numeric(3, 1))
    fecha_emision: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    idempotency_key: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), unique=True)
    emitida_por: Mapped[int] = mapped_column(BigInteger, ForeignKey("cuentas.id"))
    ip_origen: Mapped[str | None] = mapped_column(INET)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class BitacoraAuditoria(Base):
    __tablename__ = "bitacora_auditoria"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    actor_cuenta_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("cuentas.id"))
    actor_servicio_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("clientes_servicio.id"))
    actor_sistema: Mapped[str | None] = mapped_column(String(60))
    evento: Mapped[str] = mapped_column(String(50))
    resultado: Mapped[str] = mapped_column(String(10), default="EXITO")
    entidad: Mapped[str | None] = mapped_column(String(40))
    entidad_id: Mapped[str | None] = mapped_column(String(40))
    detalle: Mapped[dict | None] = mapped_column(JSONB)
    ip_origen: Mapped[str | None] = mapped_column(INET)
    request_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
