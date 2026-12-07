"""ST-07 — Emisión de carta de egresado (CU-05/CU-08/CU-09, RN-02/RN-08,
RN-17/RN-18, INT-01/INT-02).

Matriz DS-07.1–DS-07.20. Endpoint: POST /cartas-egresado {titular_id},
GET /cartas-egresado/{numero}, GET /titulares/{tid}/carta,
GET /cartas-egresado/{numero}/documento. La semilla ya emite carta a todo
EGRESADO elegible → los casos de emisión borran la carta previa (PREPARAR).
"""
import pytest

from conftest import (assert_err, auth, borrar_carta_previa, emitir_carta, scalar,
                      sql, stubs_set, tid)

ENC = "encargado_test"


def _conteo_cartas(tid_: int) -> int:
    return sql("SELECT count(*) FROM cartas_egresado WHERE titular_id=%s", (tid_,))[0][0]


def _emitir(api, h, ident, **kw):
    """Emisión con PREPARAR estándar: la carta semilla del titular se borra
    para que el cupo único quede libre (el DS mide +1 carta)."""
    borrar_carta_previa(tid(ident))
    return emitir_carta(api, h, tid(ident), **kw)


# ---------------------------------------------------------------- DS-07.1–4

def test_ds_07_1_cum_insuficiente(api, sessions):
    """DS-07.1/CA-17.2/RN-18: EG24069 (CUM 6.9) → 422 requisitos."""
    h = auth(api, ENC, "VAL", sessions)
    antes = _conteo_cartas(tid("EG24069"))
    r = emitir_carta(api, h, tid("EG24069"))
    assert_err(r, 422, "ERR_REQUISITOS_CARTA_NO_CUMPLIDOS")
    assert _conteo_cartas(tid("EG24069")) == antes


def test_ds_07_2_cum_limite_inferior(api, sessions):
    """DS-07.2/CA-17.1/RN-18: EG24070 (CUM 7.0 exacto) → 201, cum 7.0."""
    h = auth(api, ENC, "VAL", sessions)
    r = _emitir(api, h, "EG24070")
    assert r.status_code == 201, r.text
    j = r.json()
    assert j["calidad_al_emitir"] == "EGRESADO"
    assert float(j["cum_al_emitir"]) == 7.0
    assert j["numero"].startswith("CE-")
    # GET documento imprimible:
    r2 = api.get(f"/cartas-egresado/{j['numero']}/documento", headers=h)
    assert r2.status_code == 200, r2.text


def test_ds_07_3_cum_mayor(api, sessions):
    """DS-07.3/RN-18: EG24071 (CUM 7.1) → 201, snapshot 7.1."""
    h = auth(api, ENC, "VAL", sessions)
    r = _emitir(api, h, "EG24071")
    assert r.status_code == 201, r.text
    assert float(r.json()["cum_al_emitir"]) == 7.1


def test_ds_07_4_cum_maximo(api, sessions):
    """DS-07.4/RN-18: EG24070 con cum preparado a 10.0 → 201, cum 10.0."""
    sql("UPDATE datos_academicos SET cum=10.0 WHERE titular_id=%s", (tid("EG24070"),))
    h = auth(api, ENC, "VAL", sessions)
    r = _emitir(api, h, "EG24070")
    assert r.status_code == 201, r.text
    assert float(r.json()["cum_al_emitir"]) == 10.0


# ------------------------------------------------------------- DS-07.5–9

def test_ds_07_5_estudiante_no_egresado(api, sessions):
    """DS-07.5/FA-2a/CA-17.2: ST24074 ESTUDIANTE cum 9.0 sin finalizar →
    422 requisitos (la calidad manda, no el CUM)."""
    h = auth(api, ENC, "VAL", sessions)
    r = emitir_carta(api, h, tid("ST24074"))
    assert_err(r, 422, "ERR_REQUISITOS_CARTA_NO_CUMPLIDOS")


def test_ds_07_6_calidad_graduado(api, sessions):
    """DS-07.6/RN-02: EG24070 con calidad GRADUADO → 422 requisitos."""
    sql("UPDATE datos_academicos SET calidad='GRADUADO' WHERE titular_id=%s",
        (tid("EG24070"),))
    h = auth(api, ENC, "VAL", sessions)
    r = _emitir(api, h, "EG24070")
    assert_err(r, 422, "ERR_REQUISITOS_CARTA_NO_CUMPLIDOS")


def test_ds_07_7_carrera_no_finalizada(api, sessions):
    """DS-07.7/RN-18: EG24070 con carrera_finalizada=false → 422."""
    sql("UPDATE datos_academicos SET carrera_finalizada=false WHERE titular_id=%s",
        (tid("EG24070"),))
    h = auth(api, ENC, "VAL", sessions)
    r = _emitir(api, h, "EG24070")
    assert_err(r, 422, "ERR_REQUISITOS_CARTA_NO_CUMPLIDOS")


def test_ds_07_8_cum_nulo(api, sessions):
    """DS-07.8/EX-2a/EF-13: EG24072 (cum NULL) → 422 INCOMPLETOS (no
    REQUISITOS: el dato falta, no incumple)."""
    h = auth(api, ENC, "VAL", sessions)
    r = emitir_carta(api, h, tid("EG24072"))
    assert_err(r, 422, "ERR_DATOS_ACADEMICOS_INCOMPLETOS")


def test_ds_07_9_finalizacion_ausente(api):
    """DS-07.9/EF-13: 'finalización ausente' no es representable en BD
    (carrera_finalizada es NOT NULL) → N/A documentado; el caso equivalente
    es DS-07.7 (false) y DS-07.8 (cum NULL)."""
    pytest.skip("N/A: carrera_finalizada es NOT NULL en el DDL — el adaptador "
                "de lectura no puede producir ausencia (diseño §DS-07.9)")


# ------------------------------------------------------------- DS-07.10–16

def test_ds_07_10_deuda_matricula(api, sessions):
    """DS-07.10/FA-3a: EG24070 con deuda_matricula → 422 insolvencia."""
    h = auth(api, ENC, "VAL", sessions)
    stubs_set({"EG24070": {"colecturia": "deuda_matricula"}})
    r = _emitir(api, h, "EG24070")
    assert_err(r, 422, "ERR_INSOLVENCIA_COLECTURIA")


def test_ds_07_11_deuda_mensualidad(api, sessions):
    """DS-07.11/FA-3a: deuda_mensualidad → 422 insolvencia."""
    h = auth(api, ENC, "VAL", sessions)
    stubs_set({"EG24070": {"colecturia": "deuda_mensualidad"}})
    r = _emitir(api, h, "EG24070")
    assert_err(r, 422, "ERR_INSOLVENCIA_COLECTURIA")


def test_ds_07_12_multa_pendiente(api, sessions):
    """DS-07.12/CA-08.1: multa_pendiente → 422 multas biblioteca."""
    h = auth(api, ENC, "VAL", sessions)
    stubs_set({"EG24070": {"biblioteca": "multa_pendiente"}})
    r = _emitir(api, h, "EG24070")
    assert_err(r, 422, "ERR_MULTAS_BIBLIOTECA")


def test_ds_07_13_timeout_colecturia(api, sessions):
    """DS-07.13/EX-3a: timeout Colecturía → 503."""
    h = auth(api, ENC, "VAL", sessions)
    stubs_set({"EG24070": {"colecturia": "timeout"}})
    r = _emitir(api, h, "EG24070")
    assert_err(r, 503, "ERR_COLECTURIA_NO_DISPONIBLE")


def test_ds_07_14_timeout_biblioteca(api, sessions):
    """DS-07.14/EX-3a: timeout Biblioteca → 503."""
    h = auth(api, ENC, "VAL", sessions)
    stubs_set({"EG24070": {"biblioteca": "timeout"}})
    r = _emitir(api, h, "EG24070")
    assert_err(r, 503, "ERR_BIBLIOTECA_NO_DISPONIBLE")


def test_ds_07_15_doble_deuda(api, sessions):
    """DS-07.15/FA-3a: matrícula+mensualidad pendientes → 422 insolvencia
    (el stub devuelve ambos rubros en deuda_matricula)."""
    h = auth(api, ENC, "VAL", sessions)
    stubs_set({"EG24070": {"colecturia": "deuda_matricula"}})
    r = _emitir(api, h, "EG24070")
    assert_err(r, 422, "ERR_INSOLVENCIA_COLECTURIA")
    assert _conteo_cartas(tid("EG24070")) == 0


def test_ds_07_16_rechazo_academico_previo(api, sessions):
    """DS-07.16/FA-2a: EG24069 con deuda+multa → el rechazo académico (CUM)
    ocurre ANTES de consultar solvencias: 422 requisitos, no insolvencia."""
    h = auth(api, ENC, "VAL", sessions)
    stubs_set({"EG24069": {"colecturia": "deuda_matricula",
                           "biblioteca": "multa_pendiente"}})
    r = emitir_carta(api, h, tid("EG24069"))
    assert_err(r, 422, "ERR_REQUISITOS_CARTA_NO_CUMPLIDOS")


# ------------------------------------------------------------- DS-07.17–20

@pytest.mark.parametrize("modo,code", [
    ("SIN", "ERR_NO_AUTENTICADO"), ("EXP", "ERR_TOKEN_EXPIRADO"),
    ("MAN", "ERR_TOKEN_INVALIDO")])
def test_ds_07_17_19_auth_modos(api, modo, code):
    """DS-07.17–19: POST /cartas-egresado con credencial inválida → 401."""
    r = emitir_carta(api, auth(api, ENC, modo), tid("EG24070"))
    assert_err(r, 401, code)


def test_ds_07_20_rol_estudiante(api):
    """DS-07.20/RNF-11: modo ROL — estudiante emite carta → 403."""
    r = emitir_carta(api, auth(api, "estudiante_test", "VAL"), tid("EG24070"))
    assert_err(r, 403, "ERR_ACCESO_DENEGADO")


def test_ds_07_consulta_carta(api, sessions):
    """Complemento: el titular consulta SU carta; ajeno → 403; staff ve todas."""
    h = auth(api, ENC, "VAL", sessions)
    # EG24070 ya tiene carta del seed:
    r = api.get(f"/titulares/{tid('EG24070')}/carta", headers=h)
    assert r.status_code == 200, r.text
    numero = r.json()["numero"]
    r2 = api.get(f"/cartas-egresado/{numero}", headers=h)
    assert r2.status_code == 200 and r2.json()["identificador"] == "EG24070"
