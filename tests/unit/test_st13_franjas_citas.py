"""ST-13 — FRANJAS_ATENCION y CITAS_FOTO: cupo (RN-15), horarios, estados,
unicidad de cita vigente y formato del comprobante.

Nivel: Unitaria (DDL). La carrera por el último cupo (conflicto de concurrencia)
se verifica en el protocolo PNF-01; aquí se valida el invariante a nivel DDL:
cupos_ocupados nunca supera cupo_max y un titular no acumula dos citas
CONFIRMADA.
"""

from datetime import date, time, timedelta

import pytest

from conftest import expect_pg_error, mk_titular

INS_F = ("INSERT INTO franjas_atencion (fecha, hora_inicio, hora_fin, cupo_max, "
         "cupos_ocupados, activo) VALUES (%s,%s,%s,%s,%s,%s) RETURNING id")
INS_C = ("INSERT INTO citas_foto (titular_id, franja_id, estado, solicitada_en) "
         "VALUES (%s,%s,%s,now()) RETURNING id")


def _mk_franja(cur, **kw):
    """Inserta una franja de atención y devuelve su id.

    La fecha base es hoy+60: fuera de la ventana sembrada (hoy-20..hoy+30)
    para no chocar con uq_franja sobre las franjas del seed."""
    base = dict(fecha=date.today() + timedelta(days=60), hi=time(8, 0), hf=time(10, 0),
                cupo=5, ocup=0, activo=True)
    base.update(kw)
    cur.execute(INS_F, (base["fecha"], base["hi"], base["hf"], base["cupo"],
                        base["ocup"], base["activo"]))
    return cur.fetchone()[0]


def _mk_cita(cur, tid, fid, estado="CONFIRMADA"):
    """Inserta una cita en estado dado y devuelve su id."""
    cur.execute(INS_C, (tid, fid, estado))
    return cur.fetchone()[0]


# ---------------------------------------------------------------------------
# DS-13.n — franja: cupo, horario, unicidad
# ---------------------------------------------------------------------------
def test_ds_32_1_franja_valida(cur, conn):
    """DS-13.1 — camino feliz: franja futura con cupo."""
    _mk_franja(cur)
    conn.rollback()


@pytest.mark.parametrize("ds, kw, sqlstate", [
    ("DS-13.2", {"cupo": 0}, "23514"),                        # cupo_max = 0
    ("DS-13.3", {"cupo": -3}, "23514"),                       # cupo_max negativo
    ("DS-13.4", {"ocup": 6, "cupo": 5}, "23514"),             # ocupados > max
    ("DS-13.5", {"ocup": -1, "cupo": 5}, "23514"),            # ocupados negativo
    ("DS-13.6", {"ocup": 5, "cupo": 5}, None),                # frontera: lleno exacto válido
    ("DS-13.7", {"hi": time(10, 0), "hf": time(8, 0)}, "23514"),  # fin < inicio
    ("DS-13.8", {"hi": time(8, 0), "hf": time(8, 0)}, "23514"),   # horarios iguales
])
def test_ds_franja_limites(cur, conn, ds, kw, sqlstate):
    """Dataset DS-13.2–13.8 sobre límites de cupo y horario de la franja."""
    if sqlstate is None:
        _mk_franja(cur, **kw)
        conn.rollback()
    else:
        base = dict(fecha=date.today() + timedelta(days=60), hi=time(8, 0),
                    hf=time(10, 0), cupo=5, ocup=0, activo=True)
        base.update(kw)
        expect_pg_error(cur, conn, sqlstate, INS_F,
                        (base["fecha"], base["hi"], base["hf"], base["cupo"],
                         base["ocup"], base["activo"]))


def test_ds_32_9_franja_unica(cur, conn):
    """DS-13.9 — uq_franja: no puede haber dos franjas mismo fecha+hora_inicio."""
    f = date.today() + timedelta(days=61)
    _mk_franja(cur, fecha=f, hi=time(9, 0))
    expect_pg_error(cur, conn, "23505", INS_F,
                    (f, time(9, 0), time(11, 0), 5, 0, True))


# ---------------------------------------------------------------------------
# DS-13.n — citas: estados, unicidad de CONFIRMADA, FK
# ---------------------------------------------------------------------------
def test_ds_32_10_cita_valida(cur, conn):
    """DS-13.10 — camino feliz."""
    tid = mk_titular(cur, "ESTUDIANTE")
    fid = _mk_franja(cur)
    _mk_cita(cur, tid, fid)
    conn.rollback()


@pytest.mark.parametrize("ds, estado, sqlstate", [
    ("DS-13.11", "CONFIRMADA", None),    # estado por defecto válido
    ("DS-13.12", "ATENDIDA", None),
    ("DS-13.13", "CANCELADA", None),
    ("DS-13.14", "NO_ASISTIO", None),
    ("DS-13.15", "PENDIENTE", "23514"),  # fuera de dominio
    ("DS-13.16", "confirmada", "23514"), # minúsculas no valen (dominio exacto)
])
def test_ds_cita_estados(cur, conn, ds, estado, sqlstate):
    """Dataset DS-13.11–13.16 sobre el dominio de estados de la cita."""
    tid = mk_titular(cur, "ESTUDIANTE")
    fid = _mk_franja(cur)
    if sqlstate is None:
        _mk_cita(cur, tid, fid, estado)
        conn.rollback()
    else:
        expect_pg_error(cur, conn, sqlstate, INS_C, (tid, fid, estado))


def test_ds_32_17_una_sola_confirmada(cur, conn):
    """DS-13.17 — uq_cita_confirmada_titular (RN-15): un titular no acumula dos
    citas CONFIRMADA, pero sí una CONFIRMADA + una CANCELADA."""
    tid = mk_titular(cur, "ESTUDIANTE")
    f1 = _mk_franja(cur, fecha=date.today() + timedelta(days=60), hi=time(8, 0))
    f2 = _mk_franja(cur, fecha=date.today() + timedelta(days=61), hi=time(8, 0))
    _mk_cita(cur, tid, f1, "CONFIRMADA")
    expect_pg_error(cur, conn, "23505", INS_C, (tid, f2, "CONFIRMADA"))
    _mk_cita(cur, tid, f2, "CANCELADA")   # estado no vigente: permitido
    conn.rollback()


def test_ds_32_18_cita_fr_fk(cur, conn):
    """DS-13.18 — la cita exige franja existente (FK)."""
    tid = mk_titular(cur, "ESTUDIANTE")
    expect_pg_error(cur, conn, "23503", INS_C, (tid, 999999999, "CONFIRMADA"))
