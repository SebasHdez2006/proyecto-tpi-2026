"""ST-03 — Gestión de expedientes (CU-04, RN-19/RN-25, EF-06).

Matriz DS-03.1–DS-03.17. Endpoints: GET /mi-expediente,
PATCH /mi-expediente/contacto, PATCH /titulares/{tid} y
GET /titulares/{tid} para el caso de edición por encargado.
"""
import pytest

from conftest import assert_err, auth, scalar, tid

EST = "estudiante_test"


# ---------------------------------------------------------------- DS-03.1–5

def test_ds_03_1_expediente_estudiante(api, sesiones):
    """DS-03.1: expediente propio del estudiante → datos exactos del seed."""
    r = api.get("/mi-expediente", headers=auth(api, EST, "VAL", sesiones))
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["identificador"] == "ST24001"
    assert j["datos_academicos"]["cum"] == 8.5
    assert j["datos_academicos"]["calidad"] == "ESTUDIANTE"
    assert j["campos_editables"] == ["telefono", "correo", "direccion"]


def test_ds_03_2_expediente_docente(api, sesiones):
    """DS-03.2: docente → expediente propio sin sección académica de estudiante."""
    r = api.get("/mi-expediente", headers=auth(api, "docente_test", "VAL", sesiones))
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["identificador"] == "DO24001" and j["tipo"] == "DOCENTE"
    assert j["datos_academicos"] is None


def test_ds_03_3_expediente_empleado(api, sesiones):
    """DS-03.3: empleado → expediente propio sin datos académicos."""
    r = api.get("/mi-expediente", headers=auth(api, "empleado_test", "VAL", sesiones))
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["identificador"] == "EM24001" and j["tipo"] == "EMPLEADO"
    assert j["datos_academicos"] is None


def test_ds_03_4_expediente_ajeno(api, sesiones):
    """DS-03.4/RN-25: el estudiante pide datos de otro titular → 403."""
    r = api.get(f"/titulares/{tid('DO24001')}",
                headers=auth(api, EST, "VAL", sesiones))
    assert_err(r, 403, "ERR_ACCESO_DENEGADO")


def test_ds_03_5_expediente_inexistente(api, sesiones):
    """DS-03.5/FA-2a: titular inexistente → 404 sin datos ajenos."""
    h = auth(api, "encargado_test", "VAL", sesiones)
    r = api.get("/titulares/999999999", headers=h)
    assert_err(r, 404, "ERR_RECURSO_NO_ENCONTRADO")
    r2 = api.get("/mi-expediente", headers=auth(api, "staff_test", "VAL", sesiones))
    # staff sin expediente (titular_id NULL) → 403 controlado, no 500.
    assert_err(r2, 403, "ERR_ACCESO_DENEGADO")


# ------------------------------------------------------------- DS-03.6–9

def test_ds_03_6_editar_contacto_propio(api, sesiones):
    """DS-03.6/RN-19: PATCH contacto propio → 200, 3 campos, resto intacto."""
    h = auth(api, EST, "VAL", sesiones)
    r = api.patch("/mi-expediente/contacto",
                  json={"telefono": "7123-4567", "correo": "prueba@example.test",
                        "direccion": "Calle 1"}, headers=h)
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["telefono"] == "7123-4567" and j["correo"] == "prueba@example.test"
    assert j["direccion"] == "Calle 1"
    # El resto del expediente quedó intacto.
    assert j["nombre_completo"] == "Estudiante Prueba"
    assert j["identificador"] == "ST24001"


def test_ds_03_7_encargado_edita_nombre(api, sesiones):
    """DS-03.7/CU-13: encargado edita nombre_completo del titular → 200."""
    h = auth(api, "encargado_test", "VAL", sesiones)
    r = api.patch(f"/titulares/{tid('ST24001')}",
                  json={"nombre_completo": "Estudiante Actualizado"}, headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["nombre_completo"] == "Estudiante Actualizado"
    # El resto intacto:
    assert r.json()["identificador"] == "ST24001"
    assert r.json()["tipo"] == "ESTUDIANTE"


def test_ds_03_8_correo_invalido(api, sesiones):
    """DS-03.8/FA-3a: correo sin @ → 400."""
    r = api.patch("/mi-expediente/contacto", json={"correo": "sin-arroba"},
                  headers=auth(api, EST, "VAL", sesiones))
    assert_err(r, 400, "ERR_SOLICITUD_INVALIDA")


def test_ds_03_9_cancelar_telefono_no_aplica(api):
    """DS-03.9: no existe endpoint de cancelación de campos — N/A por diseño.

    Se deja constancia ejecutable: un PATCH con telefono=null (borrado)
    sí está permitido por el contrato (los 3 campos aceptan null); lo que
    no existe es un verbo DELETE sobre el campo.
    """
    pytest.skip("N/A: el contrato no define cancelación de datos personales")


# ----------------------------------------------------------- DS-03.10–12

def test_ds_03_10_campo_bloqueado_cum(api, sesiones):
    """DS-03.10/EX-3a/RN-19: el usuario intenta editar 'cum' → 403."""
    r = api.patch(f"/titulares/{tid('ST24001')}", json={"cum": 9.9},
                  headers=auth(api, EST, "VAL", sesiones))
    assert_err(r, 403, "ERR_CAMPO_BLOQUEADO")
    # Y el valor no cambió:
    assert scalar("SELECT cum FROM datos_academicos da JOIN titulares t "
                  "ON da.titular_id=t.id WHERE t.identificador='ST24001'") == 8.5


def test_ds_03_11_estado_y_telefono_bloqueados(api, sesiones):
    """DS-03.11/EX-3a: PATCH {estado, telefono} → 403; ni estado ni teléfono
    cambian (todo-o-nada: el campo bloqueado invalida la petición completa)."""
    tel_antes = scalar("SELECT telefono FROM titulares WHERE identificador='ST24001'")
    r = api.patch(f"/titulares/{tid('ST24001')}",
                  json={"estado": "INACTIVO", "telefono": "0000-0000"},
                  headers=auth(api, EST, "VAL", sesiones))
    assert_err(r, 403, "ERR_CAMPO_BLOQUEADO")
    assert scalar("SELECT estado FROM titulares WHERE identificador='ST24001'") == "ACTIVO"
    assert scalar("SELECT telefono FROM titulares WHERE identificador='ST24001'") == tel_antes


def test_ds_03_12_telefono_largo(api, sesiones):
    """DS-03.12/FA-3a: teléfono de 31 caracteres → 400 (max_length=30)."""
    r = api.patch("/mi-expediente/contacto", json={"telefono": "9" * 31},
                  headers=auth(api, EST, "VAL", sesiones))
    assert_err(r, 400, "ERR_SOLICITUD_INVALIDA")


# ------------------------------------------------------- DS-03.13–17 auth

def test_ds_03_13_token_expirado(api):
    """DS-03.13/EX-3a: edición con token EXP → 401."""
    r = api.patch("/mi-expediente/contacto", json={"telefono": "1234"},
                  headers=auth(api, EST, "EXP"))
    assert_err(r, 401, "ERR_TOKEN_EXPIRADO")


@pytest.mark.parametrize("modo,code", [
    ("SIN", "ERR_NO_AUTENTICADO"), ("EXP", "ERR_TOKEN_EXPIRADO"),
    ("MAN", "ERR_TOKEN_INVALIDO")])
def test_ds_03_14_16_consulta_auth(api, modo, code):
    """DS-03.14–16: consulta de expediente con credencial inválida → 401."""
    r = api.get("/mi-expediente", headers=auth(api, EST, modo))
    assert_err(r, 401, code)


def test_ds_03_17_rol_ajeno(api, sesiones):
    """DS-03.17/RNF-11: modo ROL — consulta de expediente ajeno → 403."""
    r = api.get("/mi-expediente", headers=auth(api, "docente_test", "VAL", sesiones))
    # El docente ve SU expediente; para el caso 'ajeno' se pide el titular
    # de otro por la ruta de gestión:
    assert r.status_code == 200
    r2 = api.get(f"/titulares/{tid('ST24001')}",
                 headers=auth(api, "docente_test", "VAL", sesiones))
    assert_err(r2, 403, "ERR_ACCESO_DENEGADO")
