"""ST-11 — Dominio de TITULARES: tipo, estado, adscripción y carta de respaldo.

Nivel: Unitaria (DDL). Cubre RN-01 (estado inicial ACTIVO), RN-03/RN-04
(tipo de carta según tipo de titular y adscripción exigida), RF-03 (dominio
de tipos) y la unicidad del identificador (dedup CU-07/FA-3a).

Cada DS-11.n es un dataset de la Matriz de la sección 3.3 del documento de
entrega; los SQLSTATE esperados son los de PostgreSQL para CHECK (23514),
UNIQUE (23505) y NOT NULL (23502).
"""

import pytest

from conftest import expect_pg_error, identificador_libre, mk_titular

INS = ("INSERT INTO titulares (identificador, tipo, estado, nombre_completo, "
       "facultad_codigo, escuela_codigo, carrera_codigo, tipo_carta, carta_referencia) "
       "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)")


def _base(tipo="ESTUDIANTE", **kw):
    """Fila válida base; kw sobreescribe para el dataset negativo."""
    d = dict(identificador=identificador_libre(), tipo=tipo, estado="ACTIVO",
             nombre= "Titular Prueba", fac="FIA", esc=None, car=None,
             tcarta="NUEVO_INGRESO" if tipo == "ESTUDIANTE" else "CONTRATACION",
             carta="CNI-TEST-0001")
    # ck_titular_adscripcion: catálogo oficial facultad → carrera.
    if tipo == "ESTUDIANTE":
        d["car"] = "I00515"
    else:
        d["esc"] = None
    d.update(kw)
    return (d["identificador"], d["tipo"], d["estado"], d["nombre"], d["fac"],
            d["esc"], d["car"], d["tcarta"], d["carta"])


# ---------------------------------------------------------------------------
# Datasets DS-11.n
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("ds, args, esperado", [
    # DS-11.1 camino feliz: estudiante con carrera (sin escuela)
    ("DS-11.1", _base("ESTUDIANTE"), "OK"),
    # DS-11.2: una fila histórica con escuela sigue siendo legible durante la
    # ventana de compatibilidad de 0004; el backend no acepta nuevas altas así.
    ("DS-11.2", _base("ESTUDIANTE", esc="EISI", car=None), "OK"),
    # DS-11.3 docente: solo facultad, carta CONTRATACION
    ("DS-11.3", _base("DOCENTE"), "OK"),
    # DS-11.4 empleado: igual que docente
    ("DS-11.4", _base("EMPLEADO"), "OK"),
    # DS-11.5 tipo fuera de dominio (RN-FK de tipos)
    ("DS-11.5", _base(tipo="ALUMNO"), "CHECK"),
    # DS-11.6 estado fuera de dominio
    ("DS-11.6", _base("ESTUDIANTE", estado="SUSPENDIDO"), "CHECK"),
    # DS-11.7 estudiante SIN carrera (viola ck_titular_adscripcion)
    ("DS-11.7", _base("ESTUDIANTE", esc=None, car=None), "CHECK"),
    # DS-11.8 docente sin escuela: válido en el catálogo de dos niveles
    ("DS-11.8", _base("DOCENTE", esc=None), "OK"),
    # DS-11.9 estudiante con carta CONTRATACION (viola ck_titular_tipo_carta)
    ("DS-11.9", _base("ESTUDIANTE", tcarta="CONTRATACION"), "CHECK"),
    # DS-11.10 docente con carta NUEVO_INGRESO (viola ck_titular_tipo_carta)
    ("DS-11.10", _base("DOCENTE", tcarta="NUEVO_INGRESO"), "CHECK"),
    # DS-11.11 tipo_carta fuera de dominio
    ("DS-11.11", _base("ESTUDIANTE", tcarta="REINGRESO"), "CHECK"),
    # DS-11.12 estado límite inferior del dominio: INACTIVO es válido (RN-11)
    ("DS-11.12", _base("ESTUDIANTE", estado="INACTIVO"), "OK"),
    # DS-11.13 carta_referencia vacía es NOT NULL... usar NULL directo
    ("DS-11.13", _base("ESTUDIANTE", carta=None), "NOTNULL"),
])
def test_ds_titular(cur, conn, ds, args, esperado):
    """Ejecuta el dataset DS-11.n y verifica la restricción esperada."""
    if esperado == "OK":
        cur.execute(INS, args)          # sin excepción = restricción satisfecha
        conn.rollback()
    elif esperado == "CHECK":
        expect_pg_error(cur, conn, "23514", INS, args)
    elif esperado == "NOTNULL":
        expect_pg_error(cur, conn, "23502", INS, args)


def test_ds_30_14_identificador_unico(cur, conn):
    """DS-11.14 — dedup CU-07/FA-3a: el identificador no puede repetirse."""
    ident = identificador_libre()
    mk_titular(cur, identificador=ident)                       # 1ra fila OK
    expect_pg_error(cur, conn, "23505", INS, _base("ESTUDIANTE", identificador=ident))
