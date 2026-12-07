"""ST-05 — Gestión de citas fotográficas (CU-12, RN-05/RN-15).

Matriz DS-05.1–DS-05.11. Endpoints: GET /citas/franjas,
POST /citas {franja_id}, GET /citas, DELETE /citas/{id}. Las franjas se
resuelven por fecha D+2 y hora (semilla), no por PK fija.
"""
import pytest

from conftest import (assert_err, auth, franja, franja_info, scalar, sql, tid)

EST = "estudiante_test"


def _citas_titular(tid_: int):
    return sql("SELECT count(*) FROM citas_foto WHERE titular_id=%s AND estado='CONFIRMADA'",
               (tid_,))[0][0]


def _ocupados(fid: int) -> int:
    return franja_info(fid)["cupos_ocupados"]


def _preparar_cupo(fid: int, ocupados: int, titulares_extra: list[str]) -> None:
    """Deja la franja con ``ocupados`` cupos tomados: UPDATE del contador +
    citas CONFIRMADA reales de otros titulares (el invariante se cumple)."""
    f = franja_info(fid)
    delta = ocupados - f["cupos_ocupados"]
    assert delta >= 0
    for i in range(delta):
        t = titulares_extra[i % len(titulares_extra)]
        # La semilla genera citas aleatorias: se cancelan las CONFIRMADA
        # previas del titular para no violar uq_cita_confirmada_titular.
        sql("UPDATE citas_foto SET estado='CANCELADA' WHERE titular_id=%s "
            "AND estado='CONFIRMADA'", (tid(t),))
        sql("INSERT INTO citas_foto (titular_id, franja_id, estado, comprobante, "
            "creada_por) VALUES (%s,%s,'CONFIRMADA',%s, NULL)",
            (tid(t), fid, f"CIT-ST-{fid}-{t}"))
    sql("UPDATE franjas_atencion SET cupos_ocupados=%s WHERE id=%s", (ocupados, fid))


def _otra_franja(fid: int) -> int:
    """Otra franja ACTIVA y FUTURA (fecha > hoy): una CONFIRMADA en una franja
    ya pasada la cierra el endpoint como NO_ASISTIO antes de evaluar el
    duplicado (AJ-17), así que el fixture debe ser de una franja vigente."""
    v = scalar("SELECT id FROM franjas_atencion WHERE id<>%s AND activo "
               "AND fecha > CURRENT_DATE ORDER BY fecha, hora_inicio LIMIT 1", (fid,))
    return int(v)


# ------------------------------------------------------------------ DS-05.1

def test_ds_05_1_cupo_disponible(api, sesiones):
    """DS-05.1/CA-06.1/RN-15: franja D+2 10:00 con 2/5 → 201, 3/5."""
    h = auth(api, EST, "VAL", sesiones)
    fid = franja("10:00")
    antes = _ocupados(fid)
    assert antes == 2
    r = api.post("/citas", json={"franja_id": fid}, headers=h)
    assert r.status_code == 201, r.text
    j = r.json()
    assert j["estado"] == "CONFIRMADA" and j["comprobante"]
    assert _ocupados(fid) == antes + 1 == 3
    assert _citas_titular(tid("ST24001")) == 1
    # La franja y la hora quedaron exactas:
    fi = franja_info(fid)
    assert j["franja_id"] == fid


def test_ds_05_franjas_listado(api, sesiones):
    """GET /citas/franjas expone disponibles = cupo_max - ocupados."""
    h = auth(api, EST, "VAL", sesiones)
    r = api.get("/citas/franjas", headers=h)
    assert r.status_code == 200, r.text
    items = r.json()["items"]
    assert items, "sin franjas"
    for it in items:
        assert it["disponibles"] == max(0, it["cupo_max"] - it["cupos_ocupados"])


# ------------------------------------------------------------- DS-05.2–3

def test_ds_05_2_ultimo_cupo(api, sesiones):
    """DS-05.2/RN-15 frontera: preparar 4/5 → la reserva deja 5/5 exactos."""
    h = auth(api, EST, "VAL", sesiones)
    fid = franja("10:00")
    _preparar_cupo(fid, 4, ["ST24074", "EG24069"])
    r = api.post("/citas", json={"franja_id": fid}, headers=h)
    assert r.status_code == 201, r.text
    assert _ocupados(fid) == 5


def test_ds_05_3_franja_llena(api, sesiones):
    """DS-05.3/FA-3a/RN-15: franja 08:00 con 1/1 → 409 ERR_SIN_CUPO."""
    h = auth(api, EST, "VAL", sesiones)
    fid = franja("08:00")
    assert _ocupados(fid) == 1
    r = api.post("/citas", json={"franja_id": fid}, headers=h)
    assert_err(r, 409, "ERR_SIN_CUPO")
    assert _ocupados(fid) == 1


# ------------------------------------------------------------- DS-05.4–6

def test_ds_05_4_cita_duplicada(api, sesiones):
    """DS-05.4/RN-15: el titular ya tiene una CONFIRMADA en otra franja →
    409 ERR_CITA_DUPLICADA, sin tocar cupos."""
    h = auth(api, EST, "VAL", sesiones)
    otra = _otra_franja(franja("10:00"))
    sql("UPDATE citas_foto SET estado='CANCELADA' WHERE titular_id=%s "
        "AND estado='CONFIRMADA'", (tid("ST24001"),))
    sql("INSERT INTO citas_foto (titular_id, franja_id, estado, comprobante) "
        "VALUES (%s,%s,'CONFIRMADA','CIT-ST-DUP-01')", (tid("ST24001"), otra))
    fid = franja("10:00")
    antes = _ocupados(fid)
    r = api.post("/citas", json={"franja_id": fid}, headers=h)
    assert_err(r, 409, "ERR_CITA_DUPLICADA")
    assert _ocupados(fid) == antes


def test_ds_05_5_franja_inactiva(api, sesiones):
    """DS-05.5/RN-15: franja desactivada → 422 ERR_FRANJA_NO_DISPONIBLE."""
    h = auth(api, EST, "VAL", sesiones)
    fid = franja("10:00")
    sql("UPDATE franjas_atencion SET activo=false WHERE id=%s", (fid,))
    r = api.post("/citas", json={"franja_id": fid}, headers=h)
    assert_err(r, 422, "ERR_FRANJA_NO_DISPONIBLE")


def test_ds_05_6_franja_inexistente(api, sesiones):
    """DS-05.6: franja_id inexistente → 404."""
    h = auth(api, "estudiante_test", "VAL", sesiones)
    maximo = scalar("SELECT COALESCE(max(id),0) FROM franjas_atencion")
    r = api.post("/citas", json={"franja_id": int(maximo) + 1}, headers=h)
    assert_err(r, 404, "ERR_RECURSO_NO_ENCONTRADO")


# ------------------------------------------------------------- DS-05.7–11

def test_ds_05_7_foto_cargada_no_bloquea(api, sesiones):
    """DS-05.7/RN-05: con foto activa CARGADA la cita se confirma igual —
    la foto sigue CARGADA (la cita no la confirma; eso es /confirmacion)."""
    h = auth(api, EST, "VAL", sesiones)
    # El estudiante sube su foto (CARGADA, activa): desactiva la CONFIRMADA.
    from conftest import foto_bytes, subir_foto
    r_f = subir_foto(api, h, tid("ST24001"), foto_bytes("PNG", 512), "mipng.png")
    assert r_f.status_code == 201, r_f.text
    fid = franja("10:00")
    r = api.post("/citas", json={"franja_id": fid}, headers=h)
    assert r.status_code == 201, r.text
    estado = scalar("SELECT estado FROM fotografias WHERE id=%s",
                    (r_f.json()["id"],))
    assert estado == "CARGADA"


@pytest.mark.parametrize("modo,code", [
    ("SIN", "ERR_NO_AUTENTICADO"), ("EXP", "ERR_TOKEN_EXPIRADO"),
    ("MAN", "ERR_TOKEN_INVALIDO")])
def test_ds_05_8_10_auth_modos(api, modo, code):
    """DS-05.8–10: POST /citas con credencial inválida → 401."""
    r = api.post("/citas", json={"franja_id": franja("10:00")},
                 headers=auth(api, EST, modo))
    assert_err(r, 401, code)


def test_ds_05_11_rol_servicio(api):
    """DS-05.11/RNF-11: un cliente de servicio (biblioteca_test) no puede
    reservar citas de usuario → 403."""
    from conftest import svc
    r = api.post("/citas", json={"franja_id": franja("10:00")}, headers=svc("biblioteca_test"))
    assert_err(r, 403, "ERR_ACCESO_DENEGADO")


def test_ds_05_cancelar_cita(api, sesiones):
    """Complemento: DELETE /citas/{id} libera el cupo (estado CANCELADA)."""
    h = auth(api, EST, "VAL", sesiones)
    fid = franja("10:00")
    r = api.post("/citas", json={"franja_id": fid}, headers=h)
    assert r.status_code == 201
    cid = r.json()["id"]
    antes = _ocupados(fid)
    r2 = api.delete(f"/citas/{cid}", headers=h)
    assert r2.status_code == 200, r2.text
    assert _ocupados(fid) == antes - 1
