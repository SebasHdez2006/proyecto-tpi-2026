"""ST-15 — CARNES y CARTAS_EGRESADO: formato de código, trámite/estado,
monto del derecho (RN-06/RN-22), unicidad del carné EMITIDO (RN-11) y
reglas de la carta de egresado (RN-17/RN-18, EF-13).

Nivel: Unitaria (DDL). Los carnés y cartas son de solo adición para
app_user (GRANT SELECT, INSERT — sin UPDATE/DELETE).
"""

from datetime import date, datetime, timedelta, timezone

import pytest

from conftest import expect_pg_error, mk_cuenta, mk_titular

INS_C = ("INSERT INTO carnes (codigo, titular_id, fotografia_id, tipo_tramite, "
         "estado, fecha_emision, fecha_vencimiento, monto_derecho, datos_qr, "
         "emitido_por) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id")
INS_F = ("INSERT INTO fotografias (titular_id, formato, tamano_bytes, origen, "
         "estado, es_activa, confirmada_en) VALUES (%s,'PNG',100,'CARGA_PREVIA','CONFIRMADA',true,now()) RETURNING id")
INS_CT = ("INSERT INTO cartas_egresado (titular_id, calidad_al_emitir, "
          "cum_al_emitir, emitida_por) VALUES (%s,%s,%s,%s) RETURNING id")


def _setup_carne(cur):
    """Titular + cuenta emisora + foto confirmada; devuelve (tid, fid, emisor)."""
    tid = mk_titular(cur, "ESTUDIANTE")
    cuenta = mk_cuenta(cur, tid, rol="ENCARGADO")
    cur.execute(INS_F, (tid,))
    fid = cur.fetchone()[0]
    return tid, fid, cuenta


# ---------------------------------------------------------------------------
# DS-15.n — carné: código, trámite, estado, monto
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("ds, codigo, tram, estado, monto, sqlstate", [
    ("DS-15.1", "AB26100", "EMISION", "EMITIDO", 0.00, None),     # camino feliz 1ra emisión
    ("DS-15.2", "CD26101", "RENOVACION", "EMITIDO", 3.00, None),   # renovación estudiante
    ("DS-15.3", "EF26102", "RENOVACION", "EMITIDO", 5.00, None),   # renovación docente $5.00
    ("DS-15.4", "GH26103", "EMISION", "ANULADO", 0.00, None),
    ("DS-15.5", "ab26104", "EMISION", "EMITIDO", 0.00, "23514"),   # minúsculas
    ("DS-15.6", "ABC26105", "EMISION", "EMITIDO", 0.00, "23514"),  # 3 letras
    ("DS-15.7", "AB2610", "EMISION", "EMITIDO", 0.00, "23514"),    # correlativo corto
    ("DS-15.8", "AB-26100", "EMISION", "EMITIDO", 0.00, "23514"),  # guion no permitido
    ("DS-15.9", "AB26100", "TRASPASO", "EMITIDO", 0.00, "23514"),  # trámite fuera de dominio
    ("DS-15.10", "AB26100", "EMISION", "PERDIDO", 0.00, "23514"),  # estado fuera de dominio
    ("DS-15.11", "AB26100", "EMISION", "EMITIDO", -0.01, "23514"), # monto negativo
    ("DS-15.12", "AB26100", "EMISION", "EMITIDO", 0.00, None),    # monto 0 válido
])
def test_ds_carne_dominios(cur, conn, ds, codigo, tram, estado, monto, sqlstate):
    """Dataset DS-15.1–15.12 sobre código/trámite/estado/monto del carné."""
    tid, fid, emisor = _setup_carne(cur)
    hoy = datetime.now(timezone.utc)
    if sqlstate is None:
        cur.execute(INS_C, (codigo, tid, fid, tram, estado, hoy,
                            hoy.date() + timedelta(days=365), monto,
                            '{"qr":"x"}', emisor))
        conn.rollback()
    else:
        expect_pg_error(cur, conn, sqlstate, INS_C,
                        (codigo, tid, fid, tram, estado, hoy,
                         hoy.date() + timedelta(days=365), monto,
                         '{"qr":"x"}', emisor))


def test_ds_34_13_un_codigo_unico(cur, conn):
    """DS-15.13 — codigo es UNIQUE (identifica al documento físico)."""
    tid, fid, emisor = _setup_carne(cur)
    hoy = datetime.now(timezone.utc)
    args = ("AB26100", tid, fid, "EMISION", "EMITIDO", hoy,
            hoy.date() + timedelta(days=365), 0.00, '{"qr":"x"}', emisor)
    cur.execute(INS_C, args)
    # segundo carné con mismo código (otro titular)
    tid2, fid2, emisor2 = _setup_carne(cur)
    expect_pg_error(cur, conn, "23505", INS_C,
                    ("AB26100", tid2, fid2, "EMISION", "EMITIDO", hoy,
                     hoy.date() + timedelta(days=365), 0.00, '{"qr":"x"}', emisor2))


def test_ds_34_14_un_emitido_por_titular(cur, conn):
    """DS-15.14 — uq_carne_emitido_titular (RN-11): a lo sumo un carné EMITIDO;
    un ANULADO/SUSTITUIDO adicional sí se permite (historial)."""
    tid, fid, emisor = _setup_carne(cur)
    hoy = datetime.now(timezone.utc)
    cur.execute(INS_C, ("AB26100", tid, fid, "EMISION", "EMITIDO", hoy,
                        hoy.date() + timedelta(days=365), 0.00, '{"qr":"x"}', emisor))
    expect_pg_error(cur, conn, "23505", INS_C,
                    ("CD26101", tid, fid, "RENOVACION", "EMITIDO", hoy,
                     hoy.date() + timedelta(days=365), 3.00, '{"qr":"x"}', emisor))
    # marcar el primero ANULADO (el CHECK no admite VENCIDO: AJ-10) y emitir el segundo
    cur.execute("UPDATE carnes SET estado='ANULADO' WHERE codigo='AB26100'")
    cur.execute(INS_C, ("CD26101", tid, fid, "RENOVACION", "EMITIDO", hoy,
                        hoy.date() + timedelta(days=365), 3.00, '{"qr":"x"}', emisor))
    conn.rollback()


# ---------------------------------------------------------------------------
# DS-15.n — carta de egresado: solo EGRESADO y CUM >= 7.0 (RN-17/RN-18)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("ds, calidad, cum, sqlstate", [
    ("DS-15.15", "EGRESADO", 7.0, None),    # frontera inferior válida
    ("DS-15.16", "EGRESADO", 9.5, None),
    ("DS-15.17", "EGRESADO", 6.9, "23514"),  # frontera: bajo el mínimo RN-18
    ("DS-15.18", "ESTUDIANTE", 8.0, "23514"),# calidad distinta de EGRESADO
    ("DS-15.19", "GRADUADO", 8.0, "23514"),  # graduado no es egresado
])
def test_ds_carta_dominios(cur, conn, ds, calidad, cum, sqlstate):
    """Dataset DS-15.15–15.19 sobre las reglas de la carta de egresado."""
    tid = mk_titular(cur, "ESTUDIANTE")
    cuenta = mk_cuenta(cur, tid, rol="ENCARGADO")
    if sqlstate is None:
        cur.execute(INS_CT, (tid, calidad, cum, cuenta))
        conn.rollback()
    else:
        expect_pg_error(cur, conn, sqlstate, INS_CT, (tid, calidad, cum, cuenta))


def test_ds_34_20_carta_snapshot_no_editable(cur, conn):
    """DS-15.20 — cartas_egresado es append-only para app_user: UPDATE/DELETE
    deben ser rechazados por privilegios (menor privilegio, RESTR)."""
    tid = mk_titular(cur, "ESTUDIANTE")
    cuenta = mk_cuenta(cur, tid, rol="ENCARGADO")
    cur.execute(INS_CT, (tid, "EGRESADO", 8.0, cuenta))
    carta_id = cur.fetchone()[0]
    expect_pg_error(cur, conn, "42501",
                    "UPDATE cartas_egresado SET cum_al_emitir=9.9 WHERE id=%s", (carta_id,))
    expect_pg_error(cur, conn, "42501",
                    "DELETE FROM cartas_egresado WHERE id=%s", (carta_id,))
