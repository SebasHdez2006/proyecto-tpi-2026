"""ST-10 — Información administrativa del entorno (CU-07 ajuste, RN-13).

Matriz DS-10.1–DS-10.10. Endpoint: GET /entorno (solo ADMINISTRADOR).
El 'modo' (internet/intranet) sale de APP_ENTORNO del .env — en el stack
de pruebas vale DESARROLLO/INTRANET; el cambio de modo es por configuración
externa, no desde la PWA (DS-10.5 verifica que PATCH no existe → 405).
"""
import pytest

from conftest import assert_err, auth, stubs_set

ADMIN = "admin_test"


# ---------------------------------------------------------------- DS-10.1–4

def test_ds_10_1_entorno_admin(api, sessions):
    """DS-10.1/CU-07/RN-13: admin consulta /entorno → modo + integraciones,
    sin secretos."""
    h = auth(api, ADMIN, "VAL", sessions)
    r = api.get("/entorno", headers=h)
    assert r.status_code == 200, r.text
    j = r.json()
    assert "modo" in j and "integraciones" in j
    assert set(j["integraciones"]) >= {"colecturia", "biblioteca", "catalogos"}
    # Sin secretos en la respuesta:
    texto = r.text.lower()
    for prohibido in ("secret", "password", "token=", "api_key=", "hash"):
        assert prohibido not in texto


@pytest.mark.parametrize("rol,sub", [
    ("ESTUDIANTE", "estudiante_test"),   # DS-10.3
    ("ENCARGADO", "encargado_test"),     # DS-10.4
])
def test_ds_10_3_4_roles_no_admin(api, sessions, rol, sub):
    """RN-13: roles no administradores → 403."""
    r = api.get("/entorno", headers=auth(api, sub, "VAL", sessions))
    assert_err(r, 403, "ERR_ACCESO_DENEGADO")


def test_ds_10_5_patch_no_permitido(api, sessions):
    """DS-10.5/guía 3.5.3: no hay endpoint de edición → PATCH → 405."""
    h = auth(api, ADMIN, "VAL", sessions)
    r = api.patch("/entorno", json={"modo": "internet"}, headers=h)
    assert_err(r, 405, "ERR_METODO_NO_PERMITIDO")
    # La configuración quedó intacta (solo era una consulta):
    r2 = api.get("/entorno", headers=h)
    assert r2.status_code == 200


# ---------------------------------------------------------------- DS-10.6

def test_ds_10_6_integracion_caida(api, sessions):
    """DS-10.6/RNF-04: con el stub de Biblioteca en timeout, /entorno la
    reporta no disponible sin exponer secretos."""
    stubs_set({"_global": {"biblioteca": "timeout"}})
    h = auth(api, ADMIN, "VAL", sessions)
    r = api.get("/entorno", headers=h)
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["integraciones"]["biblioteca"]["disponible"] is False
    # Nunca credenciales en la respuesta (RNF-10):
    assert "svc_" not in r.text and "Bearer " not in r.text


# ---------------------------------------------------------------- DS-10.7–10

@pytest.mark.parametrize("modo,code", [
    ("SIN", "ERR_NO_AUTENTICADO"), ("EXP", "ERR_TOKEN_EXPIRADO"),
    ("MAN", "ERR_TOKEN_INVALIDO")])
def test_ds_10_7_9_auth_modos(api, modo, code):
    """DS-10.7–9: /entorno con credencial inválida → 401."""
    r = api.get("/entorno", headers=auth(api, ADMIN, modo))
    assert_err(r, 401, code)


def test_ds_10_10_rol_estudiante(api, sessions):
    """DS-10.10/RNF-11: modo ROL estudiante → 403."""
    r = api.get("/entorno", headers=auth(api, "estudiante_test", "VAL", sessions))
    assert_err(r, 403, "ERR_ACCESO_DENEGADO")
