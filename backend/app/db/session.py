"""Engine y sesión de SQLAlchemy hacia PostgreSQL.

``engine`` es global a la app (un pool de conexiones por proceso); cada
petición obtiene su propia ``Session`` vía la dependencia ``get_db`` y la
cierra al terminar — nunca se comparten sesiones entre requests porque
SQLAlchemy Session no es thread-safe.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

# pool_pre_ping=True hace un SELECT 1 barato antes de reutilizar una conexión
# del pool: evita errores si Postgres cerró conexiones otras (restart,
# idle timeout) entre peticiones.
engine = create_engine(settings.database_url, pool_pre_ping=True)

# autoflush=False evita escrituras implícitas sorpresa; autocommit=False
# mantiene el control explícito: la unidad de trabajo real es el db.commit()
# que cada endpoint ejecuta tras validar y registrar bitácora.
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db():
    """Dependencia FastAPI: cede una Session nueva y la cierra al final.

    El ``finally`` garantiza el cierre aunque el endpoint lance excepción —
    las conexiones devueltas al pool quedan limpias para la siguiente
    petición. Como es generador, FastAPI lo trata como dependency con
    teardown (yield dependency).
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
