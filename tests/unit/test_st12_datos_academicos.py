"""ST-12 — DATOS_ACADEMICOS: calidad, CUM (límites RN-17/RN-18), cuota y
regla 1:1 solo-estudiantes (RN-02, RF-03, RN-04).

Nivel: Unitaria (DDL + trigger). Los límites de CUM son [0.0, 10.0] con un
decimal (SUPUESTO del acuerdo de la Etapa 2); la carta de egresado exige
calidad EGRESADO + carrera_finalizada + CUM >= 7.0 (RN-18, EF-13).
"""

import pytest

from conftest import expect_pg_error, mk_titular

INS = ("INSERT INTO datos_academicos (titular_id, calidad, cum, "
       "carrera_finalizada, cuota_mensual) VALUES (%s,%s,%s,%s,%s)")


def _mk_estudiante(cur):
    """Titular ESTUDIANTE válido (adscripción por carrera)."""
    return mk_titular(cur, "ESTUDIANTE")


# ---------------------------------------------------------------------------
# DS-12.n — valores de calidad y frontera de CUM
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("ds, calidad, cum, finalizada, cuota, esperado, sqlstate", [
    ("DS-12.1", "ESTUDIANTE", 8.5, False, 25.00, "OK", None),      # camino feliz
    ("DS-12.2", "EGRESADO",   7.0, True,  40.00, "OK", None),      # frontera carta: cum=7.0 exacto
    ("DS-12.3", "GRADUADO",   9.9, True,  60.00, "OK", None),
    ("DS-12.4", "ESTUDIANTE", 0.0, False, 10.00, "OK", None),      # CUM mínimo exacto
    ("DS-12.5", "ESTUDIANTE", 10.0, False, 10.00, "OK", None),     # CUM máximo exacto
    ("DS-12.6", "ESTUDIANTE", None, False, 10.00, "OK", None),     # EF-13: CUM NULL es válido
    ("DS-12.7", "ESTUDIANTE", -0.1, False, 10.00, "FAIL", "23514"),# inmediatamente bajo el mínimo
    ("DS-12.8", "ESTUDIANTE", 10.1, False, 10.00, "FAIL", "23514"),# inmediatamente sobre el máximo
    ("DS-12.9", "BACHILLER",  8.0, False, 10.00, "FAIL", "23514"),# calidad fuera de dominio
    ("DS-12.10", "ESTUDIANTE", 8.0, False, -0.01, "FAIL", "23514"),# cuota negativa
    ("DS-12.11", "ESTUDIANTE", 8.0, False, 0.00, "OK", None),      # cuota cero es válida (RN-04)
])
def test_ds_datos_academicos(cur, conn, ds, calidad, cum, finalizada, cuota, esperado, sqlstate):
    """Dataset DS-12.n sobre calidad/CUM/cuota de datos_academicos."""
    tid = _mk_estudiante(cur)
    if esperado == "OK":
        cur.execute(INS, (tid, calidad, cum, finalizada, cuota))
        conn.rollback()
    else:
        expect_pg_error(cur, conn, sqlstate, INS, (tid, calidad, cum, finalizada, cuota))


def test_ds_31_12_solo_estudiantes(cur, conn):
    """DS-12.12 — trigger tg_datos_academicos_estudiante (RN-02/RF-03):
    un DOCENTE no puede tener fila en datos_academicos."""
    tid = mk_titular(cur, "DOCENTE")
    expect_pg_error(cur, conn, "P0001",
                    INS, (tid, "ESTUDIANTE", 8.0, False, 10.00))


def test_ds_31_13_uno_a_uno(cur, conn):
    """DS-12.13 — titular_id es PK: una sola fila de datos académicos por titular."""
    tid = _mk_estudiante(cur)
    cur.execute(INS, (tid, "ESTUDIANTE", 8.0, False, 10.00))
    expect_pg_error(cur, conn, "23505", INS, (tid, "EGRESADO", 8.5, True, 20.00))


def test_ds_31_14_titular_inexistente(cur, conn):
    """DS-12.14 — el trigger dispara ANTES que la FK: un titular_id inexistente
    también es rechazado (P0001), por lo que la FK nunca llega a evaluarse."""
    expect_pg_error(cur, conn, "P0001", INS, (999999999, "ESTUDIANTE", 8.0, False, 10.00))
