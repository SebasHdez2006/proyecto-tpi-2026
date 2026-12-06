"""Entorno de ejecución de Alembic para el backend.

Alembic compara los modelos ORM de ``app/models`` con la base de datos y
aplica las migraciones de ``alembic/versions/``. La URL de conexión sale de
``settings.database_url`` (DATABASE_URL del entorno), no del alembic.ini —
la configuración real vive en las variables de entorno del contenedor.

Uso (dentro del contenedor app, según AGENTS.md):
    alembic upgrade head      # aplicar migraciones pendientes
    alembic revision --autogenerate -m "..."   # generar migración nueva
"""
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.core.config import settings
from app.models.base import Base
# Importar domain registra todas las tablas en Base.metadata — sin él,
# Alembic no vería los modelos y autogenerate produciría migraciones vacías.
from app.models import domain  # noqa: F401

# Configuración de Alembic leída de alembic.ini (logging, script_location).
config = context.config
# La URL real se inyecta desde settings: alembic.ini no lleva credenciales.
config.set_main_option("sqlalchemy.url", settings.database_url)

# Configura el logging de Alembic según el [loggers] del alembic.ini.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Metadata ORM que Alembic usa como referencia del "estado deseado" del esquema.
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Migraciones en modo offline: genera el SQL sin conectarse a la BD.

    Útil para revisar el DDL que se aplicaría (``alembic upgrade head
    --sql``) o para aplicarlo manualmente con psql en otro entorno.
    """
    context.configure(url=settings.database_url, target_metadata=target_metadata,
                      literal_binds=True, dialect_opts={"paramstyle": "named"})
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Migraciones en modo online: conexión real a Postgres.

    Usa NullPool porque las migraciones son operaciones cortas y no
    necesitan pool de conexiones — cada migración abre y cierra la suya.
    """
    section = config.get_section(config.config_ini_section, {})
    section["sqlalchemy.url"] = settings.database_url
    connectable = engine_from_config(section, prefix="sqlalchemy.", poolclass=pool.NullPool)
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


# Alembic decide el modo: --sql en la línea de comandos → offline;
# ejecución normal → online.
if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
