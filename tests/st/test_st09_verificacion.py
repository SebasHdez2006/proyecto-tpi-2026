"""ST-09 — Verificación de autenticidad y vigencia (CU-14, RN-12/RN-16/
RN-21/RN-23, INT-08).

Matriz DS-09.1–DS-09.20. Endpoints: GET /carnes/{codigo}/verificacion
(ficha autenticada de usuario) y GET /carnes/{codigo}/vigencia (servicio
BIBLIOTECA). Vigencia = EMITIDO + fecha_vencimiento >= hoy + titular ACTIVO.
"""
import pytest

from conftest import assert_err, auth, scalar, sql, svc, tid

BIBLIOTECA = "biblioteca_test"
COLECTURIA = "colecturia_test"
REVOCADO = "servicio_revocado_test"

VIGENCIA = "/carnes/{}/vigencia"
VERIF = "/carnes/{}/verificacion"


def _vigencia(api, codigo, headers):
    return api.get(VIGENCIA.format(codigo), headers=headers)


# ---------------------------------------------------------------- DS-09.1–5

def test_ds_09_1_vigencia_emitido(api):
    """DS-09.1/CA-20.1/RN-23: EM26001 por BIBLIOTECA → vigente."""
    r = _vigencia(api, "EM26001", svc(BIBLIOTECA))
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["existe"] is True and j["vigente"] is True
    assert j["estado"] == "EMITIDO" and j["estado_institucional"] == "ACTIVO"
    assert j["tipo_titular"] == "EMPLEADO"


def test_ds_09_2_verificacion_qr(api, sessions):
    """DS-09.2/RF-12/RN-12: el empleado verifica EM26001 (canal QR→código)."""
    h = auth(api, "empleado_test", "VAL", sessions)
    r = api.get(VERIF.format("EM26001"), headers=h)
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["codigo"] == "EM26001" and j["vigente"] is True
    assert j["titular"]["identificador"] == "EM24001"
    assert j["datos_qr"]  # el QR firmado viaja para cotejo offline


def test_ds_09_3_verificacion_manual(api, sessions):
    """DS-09.3/RF-12: encargado ingresa el código manual → ficha vigente."""
    h = auth(api, "encargado_test", "VAL", sessions)
    r = api.get(VERIF.format("EM26001"), headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["vigente"] is True
    assert r.json()["titular"]["nombre_completo"]


def test_ds_09_4_verificacion_inexistente(api, sessions):
    """DS-09.4/FA-2a: ZZ99999 por usuario → 404 'carné inválido'."""
    h = auth(api, "empleado_test", "VAL", sessions)
    r = api.get(VERIF.format("ZZ99999"), headers=h)
    assert_err(r, 404, "ERR_RECURSO_NO_ENCONTRADO")


def test_ds_09_5_vigencia_inexistente(api):
    """DS-09.5/FA-2a: ZZ99999 por BIBLIOTECA → 404 sin datos del titular."""
    r = _vigencia(api, "ZZ99999", svc(BIBLIOTECA))
    assert_err(r, 404, "ERR_RECURSO_NO_ENCONTRADO")


# ---------------------------------------------------------------- DS-09.6–11

def test_ds_09_6_carnet_vencido_fecha(api):
    """DS-09.6/FA-2b/RN-16: ST26081 EMITIDO pero vencido → vigente=false."""
    r = _vigencia(api, "ST26081", svc(BIBLIOTECA))
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["existe"] is True and j["vigente"] is False
    assert j["estado_institucional"] == "ACTIVO" and j["tipo_titular"] == "ESTUDIANTE"


def test_ds_09_7_carnet_anulado(api):
    """DS-09.7/RN-16: ST26082 ANULADO → vigente=false."""
    r = _vigencia(api, "ST26082", svc(BIBLIOTECA))
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["existe"] is True and j["vigente"] is False
    assert j["estado"] == "ANULADO"


def test_ds_09_8_titular_inactivo(api):
    """DS-09.8/FA-2b: EM26001 con titular INACTIVO → vigente=false."""
    sql("UPDATE titulares SET estado='INACTIVO' WHERE identificador='EM24001'")
    r = _vigencia(api, "EM26001", svc(BIBLIOTECA))
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["vigente"] is False and j["estado_institucional"] == "INACTIVO"
    assert j["tipo_titular"] == "EMPLEADO"


@pytest.mark.parametrize("dias,esperado", [
    (-1, False), (0, True), (1, True)])
def test_ds_09_9_11_frontera_vencimiento(api, dias, esperado):
    """DS-09.9–11/RN-16 frontera inclusiva: vencimiento D-1/D/D+1."""
    sql("UPDATE carnes SET fecha_vencimiento=CURRENT_DATE + %s WHERE codigo='EM26001'",
        (dias,))
    r = _vigencia(api, "EM26001", svc(BIBLIOTECA))
    assert r.status_code == 200, r.text
    assert r.json()["vigente"] is esperado


# ------------------------------------------------------------- DS-09.12–16

def test_ds_09_12_13_credencial(api):
    """DS-09.12/13/EX-1a: clave ausente y alterada → 401."""
    for h in ({}, {"Authorization": "Bearer svc_biblioteca_test_falsa"}):
        r = _vigencia(api, "EM26001", h)
        assert_err(r, 401, "ERR_CREDENCIAL_SERVICIO_INVALIDA")


def test_ds_09_14_revocado(api):
    """DS-09.14/EX-1a: servicio revocado → 401."""
    r = _vigencia(api, "EM26001", svc(REVOCADO))
    assert_err(r, 401, "ERR_CREDENCIAL_SERVICIO_INVALIDA")


def test_ds_09_15_servicio_sin_permiso(api):
    """DS-09.15/RN-21: colecturia_test sobre vigencia → 403."""
    r = _vigencia(api, "EM26001", svc(COLECTURIA))
    assert_err(r, 403, "ERR_ACCESO_DENEGADO")


def test_ds_09_16_mixto(api):
    """DS-09.16/mixto: [EM26001, ZZ99999, ST26081] → 200/404/200."""
    esperados = [("EM26001", 200), ("ZZ99999", 404), ("ST26081", 200)]
    for codigo, http in esperados:
        r = _vigencia(api, codigo, svc(BIBLIOTECA))
        assert r.status_code == http, f"{codigo}: {r.status_code}"
        if http == 404:
            assert_err(r, 404, "ERR_RECURSO_NO_ENCONTRADO")
        else:
            j = r.json()
            assert j["existe"] is True
            assert j["vigente"] is (codigo == "EM26001")


# ------------------------------------------------------------- DS-09.17–20

@pytest.mark.parametrize("modo,code", [
    ("SIN", "ERR_NO_AUTENTICADO"), ("EXP", "ERR_TOKEN_EXPIRADO"),
    ("MAN", "ERR_TOKEN_INVALIDO")])
def test_ds_09_17_19_auth_modos(api, modo, code):
    """DS-09.17–19: verificación manual con credencial inválida → 401."""
    r = api.get(VERIF.format("EM26001"), headers=auth(api, "empleado_test", modo))
    assert_err(r, 401, code)


def test_ds_09_20_servicio_en_ficha(api):
    """DS-09.20/RNF-11: servicio colecturia en la ficha humana → 403."""
    r = api.get(VERIF.format("EM26001"), headers=svc(COLECTURIA))
    assert_err(r, 403, "ERR_ACCESO_DENEGADO")
