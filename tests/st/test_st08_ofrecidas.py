"""ST-08 — Consulta externa de datos del estudiante (CU-10/CU-11, RN-04,
RN-17/RN-20/RN-21, INT-03/INT-05).

Matriz DS-08.1–DS-08.19. Endpoints: GET /estudiantes/{identificador}/
cuota-mensual (solo COLECTURIA) y GET /estudiantes/{identificador}/
datos-academicos (solo PROCESO_GRADO). Auth: Bearer api_key de servicio.
"""
import pytest

from conftest import assert_err, scalar, sql, svc, tid

COLECTURIA = "colecturia_test"
PROCESO = "proceso_grado_test"
REVOCADO = "servicio_revocado_test"

CUOTA = "/estudiantes/{}/cuota-mensual"
ACADEMICOS = "/estudiantes/{}/datos-academicos"


# ---------------------------------------------------------------- DS-08.1–3

def test_ds_08_1_cuota_estudiante(api):
    """DS-08.1/CA-10.1/RN-04: cuota de ST24001 → 25.00 exacto."""
    r = api.get(CUOTA.format("ST24001"), headers=svc(COLECTURIA))
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["identificador"] == "ST24001" and j["estado"] == "ACTIVO"
    assert j["calidad"] == "ESTUDIANTE" and float(j["cuota_mensual"]) == 25.0


def test_ds_08_2_cuota_cero(api):
    """DS-08.2/RN-04: cuota 0.00 exacta (ST00003)."""
    r = api.get(CUOTA.format("ST00003"), headers=svc(COLECTURIA))
    assert r.status_code == 200, r.text
    assert float(r.json()["cuota_mensual"]) == 0.0


def test_ds_08_3_cuota_limite(api):
    """DS-08.3/RN-04 límite: cuota preparada a 0.01 → 0.01 exacto."""
    sql("UPDATE datos_academicos SET cuota_mensual=0.01 WHERE titular_id=%s",
        (tid("ST24001"),))
    r = api.get(CUOTA.format("ST24001"), headers=svc(COLECTURIA))
    assert r.status_code == 200, r.text
    assert float(r.json()["cuota_mensual"]) == 0.01


# ---------------------------------------------------------------- DS-08.4–9

def test_ds_08_4_academicos_estudiante(api):
    """DS-08.4/CA-16.1/RN-17/20: datos de ST24001 → EGRESADO? no: ESTUDIANTE
    8.5, finalizada false, sin decisión de inscripción."""
    r = api.get(ACADEMICOS.format("ST24001"), headers=svc(PROCESO))
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["estado"] == "ACTIVO" and j["calidad"] == "ESTUDIANTE"
    assert float(j["cum"]) == 8.5 and j["carrera_finalizada"] is False
    # El contrato no incluye decisión de inscripción:
    assert "decision" not in j and "inscripcion" not in j


@pytest.mark.parametrize("ident,cum,fin", [
    ("EG24069", 6.9, True),   # DS-08.5
    ("EG24070", 7.0, True),   # DS-08.6
    ("EG24071", 7.1, True),   # DS-08.7
])
def test_ds_08_5_7_academicos_egresados(api, ident, cum, fin):
    """EGRESADO con CUM exacto del seed; sin decisión de inscripción."""
    r = api.get(ACADEMICOS.format(ident), headers=svc(PROCESO))
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["calidad"] == "EGRESADO" and j["carrera_finalizada"] is fin
    assert float(j["cum"]) == cum
    assert "decision" not in j


def test_ds_08_8_cum_nulo(api):
    """DS-08.8/FA-3b: EG24072 → EGRESADO, cum=null, finalizada=true."""
    r = api.get(ACADEMICOS.format("EG24072"), headers=svc(PROCESO))
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["calidad"] == "EGRESADO" and j["cum"] is None
    assert j["carrera_finalizada"] is True


def test_ds_08_9_finalizacion_ausente(api):
    """DS-08.9: 'finalización ausente' no es representable (NOT NULL) →
    N/A documentado; el caso límite real es DS-08.8 (cum null)."""
    pytest.skip("N/A: carrera_finalizada es NOT NULL en el DDL")


# ------------------------------------------------------------- DS-08.10–11

@pytest.mark.parametrize("ruta", [CUOTA, ACADEMICOS])
def test_ds_08_10_11_inexistente(api, ruta):
    """DS-08.10/11/FA-3a: identificador inexistente → 404 en ambos."""
    r = api.get(ruta.format("ZZ99999"),
                headers=svc(COLECTURIA if ruta == CUOTA else PROCESO))
    assert_err(r, 404, "ERR_RECURSO_NO_ENCONTRADO")


# ------------------------------------------------------------- DS-08.12–18

def test_ds_08_12_13_credencial(api):
    """DS-08.12/13/EX-2a: clave ausente y alterada → 401."""
    for h in ({}, {"Authorization": "Bearer svc_colecturia_test_clave_falsa"}):
        r = api.get(CUOTA.format("ST24001"), headers=h)
        assert_err(r, 401, "ERR_CREDENCIAL_SERVICIO_INVALIDA")


def test_ds_08_14_servicio_sin_permiso(api):
    """DS-08.14/RN-21: cuota consultada por proceso_grado → 403."""
    r = api.get(CUOTA.format("ST24001"), headers=svc(PROCESO))
    assert_err(r, 403, "ERR_ACCESO_DENEGADO")


def test_ds_08_15_16_academicos_credencial(api):
    """DS-08.15/16: clave ausente/alterada en datos-academicos → 401."""
    r = api.get(ACADEMICOS.format("ST24001"))
    assert_err(r, 401, "ERR_CREDENCIAL_SERVICIO_INVALIDA")
    r2 = api.get(ACADEMICOS.format("ST24001"),
                 headers={"Authorization": "Bearer clave-alterada"})
    assert_err(r2, 401, "ERR_CREDENCIAL_SERVICIO_INVALIDA")


def test_ds_08_17_revocado(api):
    """DS-08.17/EX-2a: servicio_revocado_test (activo=false) → 401."""
    r = api.get(ACADEMICOS.format("ST24001"), headers=svc(REVOCADO))
    assert_err(r, 401, "ERR_CREDENCIAL_SERVICIO_INVALIDA")


def test_ds_08_18_colecturia_en_academicos(api):
    """DS-08.18/RN-21: datos-academicos por colecturia → 403."""
    r = api.get(ACADEMICOS.format("ST24001"), headers=svc(COLECTURIA))
    assert_err(r, 403, "ERR_ACCESO_DENEGADO")


def test_ds_08_19_mixto(api):
    """DS-08.19/mixto: [ST24001, ZZ99999, ST00003] en cuota → 200/404/200."""
    esperados = [("ST24001", 200), ("ZZ99999", 404), ("ST00003", 200)]
    for ident, http in esperados:
        r = api.get(CUOTA.format(ident), headers=svc(COLECTURIA))
        assert r.status_code == http, f"{ident}: {r.status_code} {r.text[:200]}"
        if http == 404:
            assert_err(r, 404, "ERR_RECURSO_NO_ENCONTRADO")
        else:
            esperado = 25.0 if ident == "ST24001" else 0.0
            assert float(r.json()["cuota_mensual"]) == esperado
