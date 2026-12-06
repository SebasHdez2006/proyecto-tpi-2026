"""Migración baseline de la PoC (Fase 0) — LEGACY, ya no se usa.

Crea la tabla `items` del demo inicial (nombre + descripción). Es el
primer y único paso de alembic de la PoC; la Etapa 2 migró a un esquema
nuevo (11 tablas de `database/schema/schema_v2.sql`, ver
`backend/alembic/versions/0001_esquema_v2.py`).

Se conserva en legacy/ solo como referencia histórica: el backend actual
ya no incluye el modelo `Item` ni monta este router. Para regenerar el
baseline real de Etapa 2: `alembic revision --autogenerate` dentro del
contenedor app (pendiente documentado en legacy/README.md).

Revision ID: 0001
Revises:
Create Date: 2026-11-09
"""
from alembic import op
import sqlalchemy as sa

# Identificadores de la migración: 0001 es la raíz (down_revision=None).
revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Crea `items`: tabla genérica de la PoC (sin FK ni constraints de negocio)."""
    op.create_table(
        "items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.String(length=1000), nullable=False, server_default=""),
    )


def downgrade() -> None:
    """Revierte: elimina la tabla items."""
    op.drop_table("items")
