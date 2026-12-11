"""ST-16 — CUENTAS, CLIENTES_SERVICIO y BITACORA_AUDITORIA: roles RBAC,
unicidad de issuer+sub, credenciales de servicio (RN-21) y append-only de la
bitácora (RF-13) + mínimo privilegio de app_user (RESTR-02).

Nivel: Unitaria (DDL + grants). La validación Argon2id de credenciales se
prueba en la suite de servicios (3.6); aquí se valida el modelo de datos.
"""

import pytest

from conftest import expect_pg_error, mk_titular

INS_C = "INSERT INTO cuentas (sub, titular_id, rol) VALUES (%s,%s,%s)"
INS_S = "INSERT INTO clientes_servicio (nombre, credencial_hash, activo) VALUES (%s,%s,%s)"
INS_B = ("INSERT INTO bitacora_auditoria (actor_cuenta_id, actor_servicio_id, "
         "evento, entidad, entidad_id) VALUES (%s,%s,%s,%s,%s)")


# ---------------------------------------------------------------------------
# DS-16.n — cuentas: roles y unicidad
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("ds, rol, sqlstate", [
    ("DS-16.1", "ESTUDIANTE", None),
    ("DS-16.2", "DOCENTE", None),
    ("DS-16.3", "EMPLEADO", None),
    ("DS-16.4", "ENCARGADO", None),
    ("DS-16.5", "ADMINISTRADOR", None),
    ("DS-16.6", "SUPERUSUARIO", "23514"),   # rol fuera de dominio RBAC
    ("DS-16.7", "admin", "23514"),          # minúsculas no valen
])
def test_ds_cuenta_roles(cur, conn, ds, rol, sqlstate):
    """Dataset DS-16.1–16.7 sobre el dominio de roles de cuentas."""
    tid = mk_titular(cur, "EMPLEADO" if rol in ("ENCARGADO", "ADMINISTRADOR")
                     else ("DOCENTE" if rol == "DOCENTE" else "ESTUDIANTE"))
    if sqlstate is None:
        cur.execute(INS_C, (f"sub_{rol.lower()}_{id(tid)}", tid, rol))
        conn.rollback()
    else:
        expect_pg_error(cur, conn, sqlstate, INS_C,
                        (f"sub_{rol.lower()}_{id(tid)}", tid, rol))


def test_ds_35_8_issuer_sub_unicos(cur, conn):
    """DS-16.8 — la pareja issuer+sub identifica una cuenta OIDC."""
    t1 = mk_titular(cur, "ESTUDIANTE")
    t2 = mk_titular(cur, "ESTUDIANTE")
    cur.execute("INSERT INTO cuentas (issuer, sub, titular_id, rol) VALUES (%s,%s,%s,%s)",
                ("https://idp-a", "sub_compartido", t1, "ESTUDIANTE"))
    # Otro emisor puede usar el mismo subject sin heredar la cuenta anterior.
    cur.execute("INSERT INTO cuentas (issuer, sub, titular_id, rol) VALUES (%s,%s,%s,%s)",
                ("https://idp-b", "sub_compartido", t2, "ESTUDIANTE"))
    t3 = mk_titular(cur, "ESTUDIANTE")
    expect_pg_error(cur, conn, "23505",
                    "INSERT INTO cuentas (issuer, sub, titular_id, rol) VALUES (%s,%s,%s,%s)",
                    ("https://idp-a", "sub_compartido", t3, "ESTUDIANTE"))


def test_ds_35_9_titular_unico_en_cuentas(cur, conn):
    """DS-16.9 — titular_id es UNIQUE en cuentas (una cuenta por titular)."""
    tid = mk_titular(cur, "ESTUDIANTE")
    cur.execute(INS_C, ("sub_t1", tid, "ESTUDIANTE"))
    expect_pg_error(cur, conn, "23505", INS_C, ("sub_t2", tid, "ESTUDIANTE"))


# ---------------------------------------------------------------------------
# DS-16.n — clientes de servicio (INSERT solo para migrador: app_user tiene
# SELECT únicamente, pues las credenciales las administra la migración)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("ds, nombre, activo, sqlstate", [
    ("DS-16.10", "servicio_alfa_test", True, None),
    ("DS-16.11", "servicio_beta_test", True, None),
    ("DS-16.12", "servicio_gamma_test", False, None),   # activo=false es válido (revocado)
    ("DS-16.13", None, True, "23502"),                # nombre NOT NULL
])
def test_ds_cliente_servicio(cur_admin, conn_admin, ds, nombre, activo, sqlstate):
    """Dataset DS-16.10–16.13 sobre clientes_servicio (conexión migrador)."""
    if sqlstate is None:
        cur_admin.execute(INS_S, (nombre, "hash_falso_de_prueba", activo))
        conn_admin.rollback()
    else:
        expect_pg_error(cur_admin, conn_admin, sqlstate, INS_S, (nombre, "hash", activo))


def test_ds_35_14_nombre_unico(cur_admin, conn_admin):
    """DS-16.14 — nombre de servicio UNIQUE (un cliente por sistema)."""
    cur_admin.execute(INS_S, ("servicio_unico_test", "h1", True))
    expect_pg_error(cur_admin, conn_admin, "23505", INS_S,
                    ("servicio_unico_test", "h2", True))


def test_ds_35_14b_app_user_no_gestiona_servicios(cur, conn):
    """DS-16.14b — app_user solo LEE clientes_servicio (RN-21): el alta de
    credenciales es tarea de migración, no de la aplicación."""
    expect_pg_error(cur, conn, "42501",
                    INS_S, ("servicio_nuevo_test", "h", True))


# ---------------------------------------------------------------------------
# DS-16.n — bitácora: un solo actor y append-only
# ---------------------------------------------------------------------------
def test_ds_35_15_bitacora_un_actor(cur, conn):
    """DS-16.15 — ck_bitacora_actor: como máximo un actor (cuenta XOR servicio).
    Usa el cliente de servicio sembrado (app_user no inserta en esa tabla)."""
    tid = mk_titular(cur, "ESTUDIANTE")
    cuenta = cur.execute("INSERT INTO cuentas (sub,titular_id,rol) VALUES ('s_b',%s,'ESTUDIANTE') RETURNING id", (tid,)).fetchone()[0]
    sid = cur.execute("SELECT id FROM clientes_servicio WHERE nombre='colecturia_test'").fetchone()[0]
    # ambos actores -> violación
    expect_pg_error(cur, conn, "23514", INS_B, (cuenta, sid, "EVENTO", "t", "1"))
    # solo servicio -> válido
    cur.execute(INS_B, (None, sid, "CONSULTA", "t", "1"))
    # solo cuenta -> válido
    cur.execute(INS_B, (cuenta, None, "EVENTO", "t", "1"))
    # ninguno -> válido (evento de sistema)
    cur.execute(INS_B, (None, None, "SISTEMA", "t", "1"))
    conn.rollback()


def test_ds_35_16_bitacora_append_only(cur, conn):
    """DS-16.16 — app_user no puede UPDATE/DELETE en bitacora (RF-13, RESTR-02)."""
    cur.execute(INS_B, (None, None, "EVENTO_PRUEBA", "t", "1"))
    bid = cur.execute("SELECT currval(pg_get_serial_sequence('bitacora_auditoria','id'))").fetchone()[0]
    expect_pg_error(cur, conn, "42501",
                    "UPDATE bitacora_auditoria SET evento='X' WHERE id=%s", (bid,))
    expect_pg_error(cur, conn, "42501",
                    "DELETE FROM bitacora_auditoria WHERE id=%s", (bid,))


def test_ds_35_17_app_user_sin_ddl(cur, conn):
    """DS-16.17 — app_user no puede crear tablas (sin privilegio DDL, RESTR-02)."""
    expect_pg_error(cur, conn, "42501",
                    "CREATE TABLE hack_test (id int)")
