"""Modelo SQLAlchemy `Item` de la PoC — LEGACY, ya no se usa.

Mapeaba la tabla `items` (id, name, description) del demo inicial de la
Fase 0, creada por `legacy/backend/alembic/versions/0001_initial.py`.

Por qué es obsoleto: la Etapa 2 usa el modelo relacional completo de 11
tablas (`backend/app/models/domain.py` + `database/schema/schema_v2.sql`),
no una tabla genérica de "items". Este archivo se conserva solo como
referencia histórica en legacy/.
"""
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Item(Base):
    """Item genérico de la PoC: solo id + name + description, sin negocio."""
    __tablename__ = "items"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(String(1000), default="")
