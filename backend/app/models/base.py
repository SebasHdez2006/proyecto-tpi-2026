"""Base declarativa de SQLAlchemy para todos los modelos del dominio.

Todos los modelos de ``domain.py`` heredan de ``Base``: sus metadatos
(``Base.metadata``) son lo que Alembic usa como ``target_metadata`` para
generar y comparar migraciones (ver ``alembic/env.py``).
"""
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Clase base declarativa; no añade columnas, solo el registro de metadata."""
    pass
