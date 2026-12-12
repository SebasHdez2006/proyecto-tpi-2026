"""ST-02 — Gestión de datos personales y titulares (CU-03, RN-01..04, RN-24).

Matriz DS-02.1–DS-02.32. Endpoints: POST/GET/PATCH /titulares{,/{id}},
POST /titulares/{id}/inactivacion, PUT /titulares/{id}/datos-academicos.
Altas como encargado_test; los stubs de Catálogos (INT-07) e Identidad
(INT-06) se simulan con filas de stubs_map.json (EF-12/EF-05).
"""
import uuid

import pytest

from conftest import (assert_err, auth, scalar, sql, stubs_set, tid)

ENC = "encargado_test"
BASE_ALTA = {"identificador": "PR26099", "tipo": "ESTUDIANTE",
             "nombre_completo": "Persona Prueba", "facultad_codigo": "FIA",
             "escuela_codigo": None, "carrera_codigo": "I00515",
             "tipo_carta": "NUEVO_INGRESO", "carta_referencia": "CNI-TEST-99"}


def _alta(api, h, **cambios):
    body = {**BASE_ALTA, **cambios}
    return api.post("/titulares", json=body, headers=h)


def _existe(ident: str) -> bool:
    return scalar("SELECT count(*) FROM titulares WHERE identificador=%s", (ident,)) > 0


# ------------------------------------------------------------------ DS-02.1–3

def test_ds_02_1_alta_estudiante(api, sesiones):
    """DS-02.1: alta base estudiante (cuota 25.00 de la carta) → 201,
    ACTIVO, datos académicos y cuenta."""
    h = auth(api, ENC, "VAL", sesiones)
    r = _alta(api, h, cuota_mensual=25.00)
    assert r.status_code == 201, r.text
    ident = "PR26099"
    t = sql("SELECT tipo, estado FROM titulares WHERE identificador=%s", (ident,))[0]
    assert t == ("ESTUDIANTE", "ACTIVO")
    d = sql("SELECT calidad, cuota_mensual FROM datos_academicos da JOIN titulares t "
            "ON da.titular_id=t.id WHERE t.identificador=%s", (ident,))[0]
    assert d[0] == "ESTUDIANTE" and float(d[1]) == 25.0
    assert scalar("SELECT count(*) FROM cuentas c JOIN titulares t ON c.titular_id=t.id "
                  "WHERE t.identificador=%s AND c.activa", (ident,)) == 1


def test_ds_02_2_alta_docente(api, sesiones):
    """DS-02.2/RN-03-04: docente → 201 sin datos_academicos."""
    h = auth(api, ENC, "VAL", sesiones)
    r = _alta(api, h, tipo="DOCENTE", escuela_codigo=None, carrera_codigo=None,
              tipo_carta="CONTRATACION", carta_referencia="CC-TEST-99")
    assert r.status_code == 201, r.text
    assert scalar("SELECT count(*) FROM datos_academicos da JOIN titulares t "
                  "ON da.titular_id=t.id WHERE t.identificador='PR26099'") == 0


def test_ds_02_3_alta_empleado(api, sesiones):
    """DS-02.3/RN-03-04: empleado → 201 sin datos_academicos."""
    h = auth(api, ENC, "VAL", sesiones)
    r = _alta(api, h, tipo="EMPLEADO", escuela_codigo=None, carrera_codigo=None,
              tipo_carta="CONTRATACION", carta_referencia="CC-TEST-99")
    assert r.status_code == 201, r.text


def test_ds_02_catalogo_dos_niveles_rechaza_escuela(api, sesiones):
    """El contrato vigente no acepta escuela_codigo en una alta."""
    h = auth(api, ENC, "VAL", sesiones)
    r = _alta(api, h, escuela_codigo="EISI")
    assert_err(r, 400, "ERR_SOLICITUD_INVALIDA")


def test_ds_02_catalogo_dos_niveles_rechaza_carrera_en_personal(api, sesiones):
    """Docentes/empleados se adscriben solo a facultad."""
    h = auth(api, ENC, "VAL", sesiones)
    r = _alta(api, h, tipo="DOCENTE", escuela_codigo=None,
              carrera_codigo="I00515", tipo_carta="CONTRATACION",
              carta_referencia="CC-TEST-99")
    assert_err(r, 400, "ERR_SOLICITUD_INVALIDA")


# -------------------------------------------------------------- DS-02.4–9

def test_ds_02_4_consulta(api, sesiones):
    """DS-02.4: GET titular ST24001 → datos exactos del seed."""
    h = auth(api, ENC, "VAL", sesiones)
    r = api.get(f"/titulares/{tid('ST24001')}", headers=h)
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["nombre_completo"] == "Estudiante Prueba"
    assert j["datos_academicos"]["cuota_mensual"] == 25.0
    assert j["datos_academicos"]["cum"] == 8.5


def test_ds_02_5_alta_duplicado(api, sesiones):
    """DS-02.5/FA-3a: identificador repetido → 409."""
    h = auth(api, ENC, "VAL", sesiones)
    r = _alta(api, h, identificador="ST24001")
    assert_err(r, 409, "ERR_IDENTIFICADOR_DUPLICADO")


def test_ds_02_6_alta_sin_carta_referencia(api, sesiones):
    """DS-02.6: falta carta_referencia → 400."""
    h = auth(api, ENC, "VAL", sesiones)
    r = _alta(api, h, carta_referencia=None)
    assert_err(r, 400, "ERR_SOLICITUD_INVALIDA")


def test_ds_02_7_alta_tipo_carta_incoherente(api, sesiones):
    """DS-02.7/RN-03: estudiante con CONTRATACION → 400."""
    h = auth(api, ENC, "VAL", sesiones)
    r = _alta(api, h, tipo_carta="CONTRATACION", carta_referencia="CC-TEST-99")
    assert_err(r, 400, "ERR_SOLICITUD_INVALIDA")


def test_ds_02_8_alta_facultad_invalida(api, sesiones):
    """DS-02.8/RN-24: facultad XXX fuera de catálogo → 422."""
    h = auth(api, ENC, "VAL", sesiones)
    r = _alta(api, h, facultad_codigo="XXX")
    assert_err(r, 422, "ERR_ADSCRIPCION_INVALIDA")


def test_ds_02_9_alta_tipo_invalido(api, sesiones):
    """DS-02.9: tipo ALUMNO fuera de dominio → 400."""
    h = auth(api, ENC, "VAL", sesiones)
    r = _alta(api, h, tipo="ALUMNO")
    assert_err(r, 400, "ERR_SOLICITUD_INVALIDA")


# --------------------------------------------------- DS-02.10–13 edición/estado

def _patch_datos(api, h, ident, **cambios):
    return api.put(f"/titulares/{tid(ident)}/datos-academicos", json=cambios, headers=h)


def test_ds_02_10_editar_datos_completos(api, sesiones):
    """DS-02.10/RN-02: calidad EGRESADO + cum 7.0 + finalizada → 200."""
    h = auth(api, ENC, "VAL", sesiones)
    r = _patch_datos(api, h, "ST24001", calidad="EGRESADO", cum=7.0,
                     carrera_finalizada=True)
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["calidad"] == "EGRESADO" and j["cum"] == 7.0 and j["carrera_finalizada"] is True


def test_ds_02_11_editar_calidad_graduado(api, sesiones):
    """DS-02.11: EG24070 a GRADUADO → 200."""
    h = auth(api, ENC, "VAL", sesiones)
    r = _patch_datos(api, h, "EG24070", calidad="GRADUADO")
    assert r.status_code == 200, r.text
    assert r.json()["calidad"] == "GRADUADO"


def test_ds_02_12_inactivar(api, sesiones):
    """DS-02.12/RN-01/RF-18: inactivación → titular y cuenta INACTIVO/false."""
    h = auth(api, ENC, "VAL", sesiones)
    r = api.post(f"/titulares/{tid('ST24001')}/inactivacion", headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["estado"] == "INACTIVO"
    t = sql("SELECT estado FROM titulares WHERE identificador='ST24001'")[0]
    assert t[0] == "INACTIVO"
    c = sql("SELECT activa FROM cuentas WHERE sub='estudiante_test'")[0]
    assert c[0] is False


def test_ds_02_13_patch_estado_rechazado(api, sesiones):
    """DS-02.13: PATCH {estado} sobre INACTIVO → 400 (estado solo por
    /inactivacion; no existe reactivación en el contrato)."""
    h = auth(api, ENC, "VAL", sesiones)
    r = api.patch(f"/titulares/{tid('IN24076')}", json={"estado": "ACTIVO"}, headers=h)
    # El estado solo cambia por /inactivacion: PATCH {estado} es bypass → 400.
    assert_err(r, 400, "ERR_SOLICITUD_INVALIDA")
    assert scalar("SELECT estado FROM titulares WHERE identificador='IN24076'") == "INACTIVO"


# ------------------------------------------------------- DS-02.14–15 fallos ext

def test_ds_02_14_catalogos_timeout(api, sesiones):
    """DS-02.14/EF-12: Catálogos no responde → 503, sin alta."""
    h = auth(api, ENC, "VAL", sesiones)
    # validar_adscripcion consulta el catálogo con la FACULTAD como clave del
    # stub; la fila _global cubre cualquier nivel (timeout en todas las llamadas).
    stubs_set({"_global": {"catalogos": "timeout"}})
    r = _alta(api, h)
    assert_err(r, 503, "ERR_CATALOGOS_NO_DISPONIBLE")
    assert not _existe("PR26099")


def test_ds_02_15_identidad_timeout_rollback(api, sesiones):
    """DS-02.15/EF-05/CA-18.1: IdP timeout en el alta → 503 y rollback total
    (ni titular, ni datos académicos, ni cuenta)."""
    h = auth(api, ENC, "VAL", sesiones)
    stubs_set({"PR26099": {"identidad": "timeout"}})
    r = _alta(api, h)
    assert_err(r, 503, "ERR_IDENTIDAD_NO_DISPONIBLE")
    assert not _existe("PR26099")
    assert scalar("SELECT count(*) FROM cuentas WHERE sub LIKE %s",
                  ("stub_PR26099%",)) == 0


# ------------------------------------------------------- DS-02.16–27 rangos RN

def test_ds_02_16_cum_negativo(api, sesiones):
    h = auth(api, ENC, "VAL", sesiones)
    r = _patch_datos(api, h, "ST24001", cum=-0.1)
    assert_err(r, 400, "ERR_SOLICITUD_INVALIDA")


@pytest.mark.parametrize("cum,ok", [(0.0, True), (0.1, True), (9.9, True), (10.0, True)])
def test_ds_02_17_20_cum_limites(api, sesiones, cum, ok):
    """DS-02.17–20: CUM en [0.0, 10.0] aceptado (NUMERIC(3,1), RN-17/18)."""
    h = auth(api, ENC, "VAL", sesiones)
    r = _patch_datos(api, h, "ST24001", cum=cum)
    assert r.status_code == 200, r.text
    assert r.json()["cum"] == cum


def test_ds_02_21_cum_sobre_10(api, sesiones):
    h = auth(api, ENC, "VAL", sesiones)
    r = _patch_datos(api, h, "ST24001", cum=10.1)
    assert_err(r, 400, "ERR_SOLICITUD_INVALIDA")


def test_ds_02_22_cuota_negativa(api, sesiones):
    h = auth(api, ENC, "VAL", sesiones)
    r = _patch_datos(api, h, "ST24001", cuota_mensual=-0.01)
    assert_err(r, 400, "ERR_SOLICITUD_INVALIDA")


@pytest.mark.parametrize("cuota", [0.00, 0.01, 99999999.98, 99999999.99])
def test_ds_02_23_26_cuota_limites(api, sesiones, cuota):
    """DS-02.23–26: cuota en [0, 99999999.99] (NUMERIC(10,2), RN-04)."""
    h = auth(api, ENC, "VAL", sesiones)
    r = _patch_datos(api, h, "ST24001", cuota_mensual=cuota)
    assert r.status_code == 200, r.text
    assert float(r.json()["cuota_mensual"]) == cuota


def test_ds_02_27_cuota_sobre_maximo(api, sesiones):
    """DS-02.27: cuota 100000000.00 desborda NUMERIC(10,2) → 400 controlado."""
    h = auth(api, ENC, "VAL", sesiones)
    r = _patch_datos(api, h, "ST24001", cuota_mensual=100000000.00)
    assert_err(r, 400, "ERR_SOLICITUD_INVALIDA")


# ------------------------------------------------------------- DS-02.28–32

def test_ds_02_28_consulta_mixta(api, sesiones):
    """DS-02.28/mixto: [ST24001, ZZ99999, DO24001] → 200/404/200 en orden."""
    h = auth(api, ENC, "VAL", sesiones)
    esperados = [("ST24001", 200), ("ZZ99999", 404), ("DO24001", 200)]
    for ident, http in esperados:
        if ident == "ZZ99999":
            r = api.get(f"/titulares/{tid('ST24001') + 999999}", headers=h)
        else:
            r = api.get(f"/titulares/{tid(ident)}", headers=h)
        assert r.status_code == http, f"{ident}: {r.status_code} {r.text[:200]}"
        if http == 404:
            assert_err(r, 404, "ERR_RECURSO_NO_ENCONTRADO")


@pytest.mark.parametrize("modo,code", [
    ("SIN", "ERR_NO_AUTENTICADO"), ("EXP", "ERR_TOKEN_EXPIRADO"),
    ("MAN", "ERR_TOKEN_INVALIDO")])
def test_ds_02_29_31_auth_modos(api, modo, code):
    """DS-02.29–31/EF-06: consulta de titular con credencial inválida."""
    r = api.get(f"/titulares/{tid('ST24001')}", headers=auth(api, ENC, modo))
    assert_err(r, 401, code)


def test_ds_02_32_rol_estudiante(api, sesiones):
    """DS-02.32/RNF-11: rol Usuario sobre endpoints de gestión → 403 donde
    no aplica (su propio titular sí puede consultarlo, RN-25)."""
    h_est = auth(api, "estudiante_test", "VAL", sesiones)
    # Propio titular: permitido (RN-25).
    r = api.get(f"/titulares/{tid('ST24001')}", headers=h_est)
    assert r.status_code == 200, r.text
    # Listado y alta son operación de ventanilla → 403.
    r2 = api.get("/titulares", headers=h_est)
    assert_err(r2, 403, "ERR_ACCESO_DENEGADO")
    r3 = api.post("/titulares", json=BASE_ALTA, headers=h_est)
    assert_err(r3, 403, "ERR_ACCESO_DENEGADO")
    # Titular ajeno → 403.
    r4 = api.get(f"/titulares/{tid('DO24001')}", headers=h_est)
    assert_err(r4, 403, "ERR_ACCESO_DENEGADO")
