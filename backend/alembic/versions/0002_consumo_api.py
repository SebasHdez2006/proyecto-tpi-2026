"""consumo_api — registro de consumo HTTP de la API (observabilidad).

Crea la tabla que llena el middleware de consumo de la app: una fila por
petición atendida con node_id, método, plantilla de ruta, status, duración,
IP real del cliente, user-agent y request_id. Es append-only (SELECT+INSERT
para app_user), igual que bitacora_auditoria.

El DDL canónico vive en database/schema/schema_v2.sql §9; aquí va embebido
porque la imagen Docker del backend solo copia backend/ (misma convención
que 0001_esquema_v2).

Revision ID: 0002_consumo_api
Revises: 0001_esquema_v2
Create Date: 2026-12-08
"""
from alembic import op

revision = "0002_consumo_api"
down_revision = "0001_esquema_v2"
branch_labels = None
depends_on = None

DDL = """
CREATE TABLE IF NOT EXISTS consumo_api (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    creado_en       TIMESTAMPTZ NOT NULL DEFAULT now(),
    node_id         VARCHAR(30)  NOT NULL,
    metodo          VARCHAR(10)  NOT NULL,
    ruta            VARCHAR(200) NOT NULL,
    status          INTEGER      NOT NULL,
    duracion_ms     INTEGER,
    ip_origen       INET,
    user_agent      VARCHAR(300),
    request_id      UUID
);
CREATE INDEX IF NOT EXISTS idx_consumo_creado_en ON consumo_api(creado_en);
CREATE INDEX IF NOT EXISTS idx_consumo_ip        ON consumo_api(ip_origen);
CREATE INDEX IF NOT EXISTS idx_consumo_ruta      ON consumo_api(ruta);
GRANT SELECT, INSERT ON consumo_api TO app_user;
"""


def upgrade() -> None:
    for stmt in DDL.split(";"):
        stmt = stmt.strip()
        if stmt:
            op.execute(stmt)


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS consumo_api")
