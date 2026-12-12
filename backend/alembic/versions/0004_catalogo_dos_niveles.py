"""Adopta la adscripción oficial UES de dos niveles.

La columna escuela_codigo se conserva para compatibilidad con filas antiguas,
pero las altas nuevas se validan como facultad -> carrera. La migración usa una
restricción transitoria que permite leer datos heredados; el normalizador de
datos sintéticos debe ejecutarse antes de PRODUCCION.
"""

from alembic import op


revision = "0004_catalogo_dos_niveles"
down_revision = "0003_issuer_cuenta"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE titulares DROP CONSTRAINT IF EXISTS ck_titular_adscripcion")
    # Compatibilidad de lectura para filas anteriores con escuela. El backend
    # ya impide crear o editar nuevas filas con escuela_codigo.
    op.execute(
        """
        ALTER TABLE titulares
        ADD CONSTRAINT ck_titular_adscripcion CHECK (
            facultad_codigo IS NOT NULL AND (
                (tipo = 'ESTUDIANTE' AND (carrera_codigo IS NOT NULL OR escuela_codigo IS NOT NULL))
                OR (tipo IN ('DOCENTE','EMPLEADO') AND (escuela_codigo IS NOT NULL OR carrera_codigo IS NULL))
            )
        )
        """
    )


def downgrade() -> None:
    op.execute("ALTER TABLE titulares DROP CONSTRAINT IF EXISTS ck_titular_adscripcion")
    op.execute(
        """
        ALTER TABLE titulares
        ADD CONSTRAINT ck_titular_adscripcion CHECK (
            facultad_codigo IS NOT NULL AND (
                (tipo = 'ESTUDIANTE' AND (escuela_codigo IS NOT NULL OR carrera_codigo IS NOT NULL))
                OR (tipo IN ('DOCENTE','EMPLEADO') AND escuela_codigo IS NOT NULL)
            )
        )
        """
    )
