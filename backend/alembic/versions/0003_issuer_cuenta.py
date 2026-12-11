"""Vincula cuentas OIDC por issuer y sub.

Revision ID: 0003_issuer_cuenta
Revises: 0002_consumo_api
Create Date: 2026-12-11
"""
from alembic import op

revision = "0003_issuer_cuenta"
down_revision = "0002_consumo_api"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE cuentas ADD COLUMN IF NOT EXISTS issuer VARCHAR(512)")
    op.execute("UPDATE cuentas SET issuer = 'LOCAL' WHERE issuer IS NULL")
    op.execute("ALTER TABLE cuentas ALTER COLUMN issuer SET DEFAULT 'LOCAL'")
    op.execute("ALTER TABLE cuentas ALTER COLUMN issuer SET NOT NULL")
    op.execute("ALTER TABLE cuentas DROP CONSTRAINT IF EXISTS cuentas_sub_key")
    op.execute("ALTER TABLE cuentas ADD CONSTRAINT uq_cuentas_issuer_sub UNIQUE (issuer, sub)")


def downgrade() -> None:
    op.execute("ALTER TABLE cuentas DROP CONSTRAINT IF EXISTS uq_cuentas_issuer_sub")
    op.execute("ALTER TABLE cuentas DROP COLUMN IF EXISTS issuer")
    op.execute("ALTER TABLE cuentas ADD CONSTRAINT cuentas_sub_key UNIQUE (sub)")
