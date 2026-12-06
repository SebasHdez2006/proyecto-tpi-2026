"""ST-14 — FOTOGRAFIAS + FOTOGRAFIA_ARCHIVOS: formato/tamaño (RN-14), origen
y estado (RN-05/RN-11), unicidad de foto activa (CU-04) y borrado en cascada
del archivo (RN-10).

Nivel: Unitaria (DDL). El blob se inserta como BYTEA real; el checksum
SHA-256 es CHAR(64).
"""

import hashlib

import pytest

from conftest import expect_pg_error, mk_titular

INS_F = ("INSERT INTO fotografias (titular_id, formato, tamano_bytes, origen, "
         "estado, es_activa, confirmada_en) VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id")
INS_A = ("INSERT INTO fotografia_archivos (fotografia_id, contenido, checksum_sha256) "
         "VALUES (%s,%s,%s)")

# Pseudo-PNG válido para el DDL (la firma real no se valida en la capa de datos).
BLOB = b"\x89PNG\r\n\x1a\n" + b"0" * 64
SHA = hashlib.sha256(BLOB).hexdigest()


def _conf_en(estado):
    """confirmada_en solo tiene sentido cuando el estado es CONFIRMADA."""
    from datetime import datetime, timezone
    return datetime.now(timezone.utc) if estado == "CONFIRMADA" else None


def _mk_foto(cur, tid, **kw):
    """Inserta una fotografía con defaults válidos; kw sobreescribe columnas.
    Devuelve el id de la fila."""
    base = dict(formato="PNG", tam=1024, origen="CARGA_PREVIA",
                estado="CARGADA", activa=True)
    base.update(kw)
    cur.execute(INS_F, (tid, base["formato"], base["tam"], base["origen"],
                        base["estado"], base["activa"], _conf_en(base["estado"])))
    return cur.fetchone()[0]


# ---------------------------------------------------------------------------
# DS-14.n — formato, tamaño, origen, estado
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("ds, kw, sqlstate", [
    ("DS-14.1", {}, None),                                        # camino feliz
    ("DS-14.2", {"formato": "JPG"}, None),                        # JPG válido
    ("DS-14.3", {"formato": "GIF"}, "23514"),                     # formato fuera de dominio
    ("DS-14.4", {"formato": "png"}, "23514"),                     # minúsculas no valen
    ("DS-14.5", {"tam": 0}, "23514"),                             # tamaño 0
    ("DS-14.6", {"tam": -5}, "23514"),                            # tamaño negativo
    ("DS-14.7", {"tam": 20971520}, None),                         # frontera: tope exacto (20 MiB)
    ("DS-14.8", {"tam": 20971521}, "23514"),                      # un byte sobre el tope
    ("DS-14.9", {"origen": "TOMA_PRESENCIAL"}, None),
    ("DS-14.10", {"origen": "CAMARA"}, "23514"),                  # origen fuera de dominio
    ("DS-14.11", {"estado": "CONFIRMADA"}, None),
    ("DS-14.12", {"estado": "RECHAZADA"}, "23514"),               # estado fuera de dominio
])
def test_ds_foto_dominios(cur, conn, ds, kw, sqlstate):
    """Dataset DS-14.1–14.12 sobre dominio de formato/tamaño/origen/estado."""
    tid = mk_titular(cur, "ESTUDIANTE")
    if sqlstate is None:
        _mk_foto(cur, tid, **kw)
        conn.rollback()
    else:
        base = dict(formato="PNG", tam=1024, origen="CARGA_PREVIA",
                    estado="CARGADA", activa=True)
        base.update(kw)
        expect_pg_error(cur, conn, sqlstate, INS_F,
                        (tid, base["formato"], base["tam"], base["origen"],
                         base["estado"], base["activa"], _conf_en(base["estado"])))


def test_ds_33_13_una_activa_por_titular(cur, conn):
    """DS-14.13 — uq_foto_activa_titular (CU-04): solo una foto es_activa."""
    tid = mk_titular(cur, "ESTUDIANTE")
    _mk_foto(cur, tid, estado="CONFIRMADA", activa=True)
    expect_pg_error(cur, conn, "23505", INS_F,
                    (tid, "PNG", 100, "CARGA_PREVIA", "CARGADA", True, None))
    # una segunda NO activa sí se permite (historial)
    _mk_foto(cur, tid, estado="CARGADA", activa=False)
    conn.rollback()


def test_ds_33_14_archivo_cascade(cur, conn):
    """DS-14.14 — el archivo BYTEA muere con su metadata (ON DELETE CASCADE);
    requiere DELETE sobre fotografias (RN-10: app_user sí lo tiene)."""
    tid = mk_titular(cur, "ESTUDIANTE")
    fid = _mk_foto(cur, tid, estado="CONFIRMADA")
    cur.execute(INS_A, (fid, BLOB, SHA))
    cur.execute("DELETE FROM fotografias WHERE id=%s", (fid,))
    cur.execute("SELECT count(*) FROM fotografia_archivos WHERE fotografia_id=%s", (fid,))
    assert cur.fetchone()[0] == 0
    conn.rollback()


def test_ds_33_15_checksum_longitud(cur, conn):
    """DS-14.15 — checksum_sha256 es CHAR(64): uno de 65 chars es rechazado
    (CHAR rellena cadenas cortas, no las trunca)."""
    tid = mk_titular(cur, "ESTUDIANTE")
    fid = _mk_foto(cur, tid)
    expect_pg_error(cur, conn, "22001", INS_A, (fid, BLOB, "a" * 65))
    conn.rollback()


def test_ds_33_16_foto_fk_titular(cur, conn):
    """DS-14.16 — la foto exige titular existente."""
    expect_pg_error(cur, conn, "23503", INS_F,
                    (999999999, "PNG", 100, "CARGA_PREVIA", "CARGADA", True, None))
