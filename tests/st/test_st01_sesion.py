"""ST-01 — Autenticación y control de acceso (CU-06, RN-13, EF-05/06/11).

Matriz DS-01.1–DS-01.15 del diseño §3.6.2.3. El login usa el canje STUB de
POST /sesion (equivale al flujo OIDC + pantalla del IdP: el IdP de pruebas
emite el JWT HS256 de desarrollo); los escenarios de IdP caído/rechazado se
simulan con filas ``identidad`` de stubs_map.json (EF-05).
"""
import time

import pytest

from conftest import assert_err, auth, login, sql, stubs_set

# ---------------------------------------------------------------- DS-01.1–5

@pytest.mark.parametrize("sub,rol", [
    ("estudiante_test", "ESTUDIANTE"),   # DS-01.1
    ("docente_test", "DOCENTE"),         # DS-01.2
    ("empleado_test", "EMPLEADO"),       # DS-01.3
    ("encargado_test", "ENCARGADO"),     # DS-01.4
    ("admin_test", "ADMINISTRADOR"),     # DS-01.5
])
def test_ds_01_login_roles(api, sub, rol, sesiones):
    """LOGIN <actor> VAL → 201 + rol exacto + sesión consultable."""
    r = api.post("/sesion", json={"code": sub, "code_verifier": "pkce-st"})
    assert r.status_code == 201, r.text
    assert r.json()["rol"] == rol
    api.cookies.clear()
    h = login(api, sub)  # segundo canje: la cookie explícita para /actual
    r2 = api.get("/sesion/actual", headers=h)
    assert r2.status_code == 200, r2.text
    assert r2.json()["sub"] == sub and r2.json()["rol"] == rol


def test_ds_01_6_login_credencial_invalida(api):
    """DS-01.6: IdP rechaza el canje → 401 ERR_NO_AUTENTICADO, sin sesión."""
    stubs_set({"estudiante_test": {"identidad": "rechazado"}})
    r = api.post("/sesion", json={"code": "estudiante_test", "code_verifier": "x"})
    assert_err(r, 401, "ERR_NO_AUTENTICADO")
    r2 = api.get("/sesion/actual")
    assert_err(r2, 401, "ERR_NO_AUTENTICADO")


def test_ds_01_7_login_cuenta_inactiva(api):
    """DS-01.7: IdP rechaza y la cuenta local está inactiva → 401."""
    stubs_set({"estudiante_test": {"identidad": "rechazado"}})
    sql("UPDATE cuentas SET activa = false WHERE sub = 'estudiante_test'")
    r = api.post("/sesion", json={"code": "estudiante_test", "code_verifier": "x"})
    assert_err(r, 401, "ERR_NO_AUTENTICADO")


def test_ds_01_8_login_idp_timeout(api):
    """DS-01.8/EF-05: IdP no responde → 503 ERR_IDENTIDAD_NO_DISPONIBLE."""
    stubs_set({"estudiante_test": {"identidad": "timeout"}})
    r = api.post("/sesion", json={"code": "estudiante_test", "code_verifier": "x"})
    assert_err(r, 503, "ERR_IDENTIDAD_NO_DISPONIBLE")
    r2 = api.get("/sesion/actual")
    assert_err(r2, 401, "ERR_NO_AUTENTICADO")


def test_ds_01_9_entorno_rol_estudiante(api, sesiones):
    """DS-01.9/RN-13: usuario autenticado sin rol admin → 403 en /entorno."""
    r = api.get("/entorno", headers=auth(api, "estudiante_test", "VAL", sesiones))
    assert_err(r, 403, "ERR_ACCESO_DENEGADO")


def test_ds_01_10_logout_revoca(api, sesiones):
    """DS-01.10/EF-06: tras /sesion/cierre el token previo da 401 REVOCADO."""
    h = auth(api, "estudiante_test", "VAL", sesiones)
    r = api.post("/sesion/cierre", headers=h, json={})
    assert r.status_code == 200, r.text
    # Reutilizar la credencial anterior (el cliente la conserva a propósito):
    r2 = api.get("/sesion/actual", headers=h)
    assert_err(r2, 401, "ERR_TOKEN_REVOCADO")


# ------------------------------------------------------- DS-01.11–14 auth mod

@pytest.mark.parametrize("modo,code", [
    ("SIN", "ERR_NO_AUTENTICADO"),     # DS-01.11
    ("EXP", "ERR_TOKEN_EXPIRADO"),     # DS-01.12
    ("MAN", "ERR_TOKEN_INVALIDO"),     # DS-01.13
])
def test_ds_01_11_13_auth_modos(api, modo, code):
    """GET /sesion/actual sin/con token vencido/manipulado → 401 exacto."""
    r = api.get("/sesion/actual", headers=auth(api, "estudiante_test", modo))
    assert_err(r, 401, code)


def test_ds_01_14_rol_sin_permiso(api, sesiones):
    """DS-01.14/RNF-11: cuenta válida pero sin permiso → 403 en /entorno."""
    r = api.get("/entorno", headers=auth(api, "estudiante_test", "VAL", sesiones))
    assert_err(r, 403, "ERR_ACCESO_DENEGADO")


def test_ds_01_15_rate_limit_login(api):
    """DS-01.15: 6 intentos fallidos consecutivos desde la misma IP → 429.

    RATE_LOGIN_POR_MIN=5: los 5 primeros fallan (403, cuenta inexistente) y
    el sexto recibe ERR_DEMASIADAS_PETICIONES. El contador vive en Redis y
    se purga en cada RESTAURAR().
    """
    codigos = []
    for _ in range(6):
        r = api.post("/sesion", json={"code": "no_existe_test", "code_verifier": "x"})
        codigos.append((r.status_code, r.json().get("error_code")))
    assert codigos[-1] == (429, "ERR_DEMASIADAS_PETICIONES"), codigos
    assert all(c[0] in (403, 429) for c in codigos), codigos
