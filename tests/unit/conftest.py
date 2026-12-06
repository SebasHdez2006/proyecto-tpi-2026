"""conftest.py — fixtures de las suites unitarias de capa de datos (ST-11 a ST-17).

Estas suites ejercitan el DDL de database/schema/schema_v2.sql directamente: restricciones
CHECK, triggers, llaves únicas, llaves foráneas y el mínimo privilegio de
`app_user`. NO prueban la API (eso corresponde a las suites ST-01.. de 3.6).

Ejecutar (con la base migrada y sembrada):
    TEST_DATABASE_URL=postgresql://app_user:***@host:5432/db \
        python -m pytest tests/unit -v

Aislamiento: cada test corre en su propia transacción que se revierte al
final (ROLLBACK), por lo que el estado sembrado nunca se contamina y el orden
de ejecución no importa.
"""

import os
import uuid

import psycopg
import pytest


def _url() -> str | None:
    """URL de la base de pruebas (TEST_DATABASE_URL o DATABASE_URL),
    normalizada al esquema postgresql:// que entiende psycopg."""
    url = os.environ.get("TEST_DATABASE_URL") or os.environ.get("DATABASE_URL")
    if not url:
        return None
    return url.replace("postgresql+psycopg://", "postgresql://").replace("postgres://", "postgresql://")


@pytest.fixture(scope="session")
def db_url():
    """URL de conexión validada una vez por sesión; skip si no hay base."""
    url = _url()
    if not url:
        pytest.skip("TEST_DATABASE_URL no definida: las suites de capa de datos "
                    "requieren una base migrada (schema/schema_v2.sql) y sembrada (seed/seed_data_v2.py).")
    try:
        with psycopg.connect(url, connect_timeout=3) as c:
            c.execute("SELECT 1")
    except Exception as e:
        pytest.skip(f"Sin conexión a la base de pruebas: {e}")
    return url


@pytest.fixture()
def conn(db_url):
    """Conexión por test como app_user; siempre termina en ROLLBACK."""
    with psycopg.connect(db_url, autocommit=False) as c:
        yield c
        c.rollback()


@pytest.fixture()
def cur(conn):
    """Cursor del test; rollback defensivo por si el test no lo hizo."""
    with conn.cursor() as c:
        yield c
        conn.rollback()


@pytest.fixture(scope="session")
def admin_url():
    """URL del usuario de migraciones para pruebas que requieren privilegios
    que app_user no tiene (p.ej. INSERT en clientes_servicio)."""
    url = os.environ.get("TEST_MIGRADOR_DATABASE_URL")
    if not url:
        pytest.skip("TEST_MIGRADOR_DATABASE_URL no definida: se requiere para "
                    "las pruebas de DDL que app_user no puede ejecutar.")
    return url.replace("postgresql+psycopg://", "postgresql://")


@pytest.fixture()
def conn_admin(admin_url):
    """Conexión por test como usuario migrador; siempre ROLLBACK."""
    with psycopg.connect(admin_url, autocommit=False) as c:
        yield c
        c.rollback()


@pytest.fixture()
def cur_admin(conn_admin):
    """Cursor del usuario migrador."""
    with conn_admin.cursor() as c:
        yield c
        conn_admin.rollback()


def identificador_libre() -> str:
    """Identificador único por ejecución (DUI/código institucional, VARCHAR(20))."""
    return "T" + uuid.uuid4().hex[:18].upper()


def mk_titular(cur, tipo="ESTUDIANTE", **kw) -> int:
    """Inserta un titular válido según ck_titular_adscripcion/ck_titular_tipo_carta
    y devuelve su id. `kw` permite sobreescribir cualquier columna para los
    datasets negativos."""
    base = dict(
        identificador=kw.pop("identificador", identificador_libre()),
        tipo=tipo,
        estado=kw.pop("estado", "ACTIVO"),
        nombre_completo=kw.pop("nombre_completo", "Titular de Prueba"),
        facultad_codigo=kw.pop("facultad_codigo", "FING"),
        tipo_carta=kw.pop("tipo_carta", "NUEVO_INGRESO" if tipo == "ESTUDIANTE" else "CONTRATACION"),
        carta_referencia=kw.pop("carta_referencia", "CNI-TEST-0001"),
    )
    # ck_titular_adscripcion: estudiante exige escuela O carrera; el resto exige escuela.
    if tipo == "ESTUDIANTE":
        base.setdefault("escuela_codigo", None)
        base.setdefault("carrera_codigo", "ISC")
    else:
        base.setdefault("escuela_codigo", "EISI")
        base.setdefault("carrera_codigo", None)
    base.update(kw)
    cols = ", ".join(base)
    ph = ", ".join(["%s"] * len(base))
    cur.execute(f"INSERT INTO titulares ({cols}) VALUES ({ph}) RETURNING id", list(base.values()))
    return cur.fetchone()[0]


def mk_cuenta(cur, titular_id: int, sub: str | None = None, rol: str | None = None) -> int:
    """Inserta una cuenta; `rol` por defecto = tipo del titular."""
    if rol is None:
        cur.execute("SELECT tipo FROM titulares WHERE id = %s", (titular_id,))
        rol = cur.fetchone()[0]
    cur.execute(
        "INSERT INTO cuentas (sub, titular_id, rol) VALUES (%s,%s,%s) RETURNING id",
        (sub or f"sub_{uuid.uuid4().hex[:20]}", titular_id, rol))
    return cur.fetchone()[0]


def expect_pg_error(cur, conn, sqlstate: str, sql: str, params=None):
    """Ejecuta `sql` y exige un error de PostgreSQL con el SQLSTATE dado.

    Usa un SAVEPOINT para que el setup previo del test sobreviva al error
    (un ROLLBACK completo lo desharía). Devuelve la excepción para inspeccionar
    constraint_name si se desea.
    """
    cur.execute("SAVEPOINT sp_expect")
    try:
        cur.execute(sql, params)
    except psycopg.Error as e:
        assert e.sqlstate == sqlstate, f"Se esperaba SQLSTATE {sqlstate}, llegó {e.sqlstate}: {e}"
        cur.execute("ROLLBACK TO SAVEPOINT sp_expect")
        cur.execute("RELEASE SAVEPOINT sp_expect")
        return e
    pytest.fail(f"La sentencia debió fallar con SQLSTATE {sqlstate} pero tuvo éxito")
