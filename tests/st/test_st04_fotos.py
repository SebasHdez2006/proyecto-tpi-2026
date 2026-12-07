"""ST-04 — Gestión de fotografías (CU-01/CU-08, RN-05/RN-09/RN-10/RN-14).

Matriz DS-04.1–DS-04.22. Endpoints: GET /titulares/{tid}/fotografias,
POST /titulares/{tid}/fotografias, GET /fotografias/{fid}/contenido,
PUT /fotografias/{fid}, POST /fotografias/{fid}/confirmacion,
DELETE /fotografias/{fid}. El fallo del "almacén de fotos" se inyecta con
la cabecera X-ST-Fallo: fotos (solo STUB/PRUEBAS — ver _fallo_fotos).
"""
import pytest

from conftest import (MAX_FOTO, assert_err, auth, foto_activa_confirmada,
                      foto_bytes, gif_bytes, scalar, sql, stubs_set, subir_foto,
                      tid)

ENC = "encargado_test"


def _foto_activa(tid_: int):
    return sql("SELECT id, estado, es_activa FROM fotografias WHERE titular_id=%s "
               "AND es_activa ORDER BY id DESC LIMIT 1", (tid_,))


def _subir(api, h, tid_, data, nombre="foto.png", extra_headers=None):
    hd = dict(h)
    if extra_headers:
        hd.update(extra_headers)
    return subir_foto(api, hd, tid_, data, nombre)


# ---------------------------------------------------------------- DS-04.1

def test_ds_04_1_listar_fotos_cargada(api, sesiones):
    """DS-04.1: ST24079 tiene foto activa CARGADA; el historial no cambia."""
    h = auth(api, ENC, "VAL", sesiones)
    antes = sql("SELECT count(*) FROM fotografias WHERE titular_id=%s", (tid("ST24079"),))[0][0]
    r = api.get(f"/titulares/{tid('ST24079')}/fotografias", headers=h)
    assert r.status_code == 200, r.text
    items = r.json()["items"]
    assert any(i["estado"] == "CARGADA" for i in items)
    assert sql("SELECT count(*) FROM fotografias WHERE titular_id=%s",
               (tid("ST24079"),))[0][0] == antes


# ------------------------------------------------------------- DS-04.2–4

def test_ds_04_2_carga_propia_primera_emision(api, sesiones):
    """DS-04.2/CA-05.2: el estudiante sube su foto (CARGA_PREVIA → CARGADA);
    sin carné EMITIDO no hay verificación de derecho (RN-09)."""
    h = auth(api, "estudiante_test", "VAL", sesiones)
    r = _subir(api, h, tid("ST24001"), foto_bytes("PNG", 1024))
    assert r.status_code == 201, r.text
    j = r.json()
    assert j["estado"] == "CARGADA" and j["origen"] == "CARGA_PREVIA"
    assert j["es_activa"] is True


def test_ds_04_3_sustituye_con_deuda_derecho(api, sesiones):
    """DS-04.3/CA-05.1: EM24001 (tiene EMITIDO) renueva foto con deuda del
    derecho en Colecturía → 422 y la foto anterior queda intacta."""
    h = auth(api, "empleado_test", "VAL", sesiones)
    tid_em = tid("EM24001")
    foto_antes = _foto_activa(tid_em)[0][0]
    stubs_set({"EM24001": {"colecturia": "deuda_matricula"}})
    r = _subir(api, h, tid_em, foto_bytes("JPG", 2048), "foto.jpg")
    assert_err(r, 422, "ERR_INSOLVENCIA_COLECTURIA")
    assert _foto_activa(tid_em)[0][0] == foto_antes


def test_ds_04_4_sustituye_solvente(api, sesiones):
    """DS-04.4/RN-09: misma sustitución con solvencia → 201; la nueva queda
    activa CARGADA y el carné EM26001 conserva su foto referenciada."""
    h = auth(api, "empleado_test", "VAL", sesiones)
    tid_em = tid("EM24001")
    foto_carne = scalar("SELECT fotografia_id FROM carnes WHERE codigo='EM26001'")
    r = _subir(api, h, tid_em, foto_bytes("JPG", 2048), "foto.jpg")
    assert r.status_code == 201, r.text
    j = r.json()
    assert j["estado"] == "CARGADA" and j["es_activa"] is True
    # El carné sigue apuntando a la foto vieja:
    assert scalar("SELECT fotografia_id FROM carnes WHERE codigo='EM26001'") == foto_carne


# --------------------------------------------------------- DS-04.5–7

def test_ds_04_5_confirmar_cargada(api, sesiones):
    """DS-04.5/CA-04.1/RN-05: staff confirma la foto CARGADA de ST24079
    con presente=true → CONFIRMADA."""
    h_enc = auth(api, ENC, "VAL", sesiones)
    fid = _foto_activa(tid("ST24079"))[0][0]
    assert sql("SELECT estado FROM fotografias WHERE id=%s", (fid,))[0][0] == "CARGADA"
    r = api.post(f"/fotografias/{fid}/confirmacion", json={"presente": True}, headers=h_enc)
    assert r.status_code == 200, r.text
    assert r.json()["estado"] == "CONFIRMADA"


def test_ds_04_6_toma_presencial_staff(api, sesiones):
    """DS-04.6: el staff sube la foto de DO24001 (TOMA_PRESENCIAL) → nace
    CONFIRMADA de una vez (RN-05)."""
    h = auth(api, ENC, "VAL", sesiones)
    r = _subir(api, h, tid("DO24001"), foto_bytes("JPG", 2048), "foto.jpg")
    assert r.status_code == 201, r.text
    j = r.json()
    assert j["estado"] == "CONFIRMADA" and j["origen"] == "TOMA_PRESENCIAL"


def test_ds_04_7_confirmar_sin_presente(api, sesiones):
    """DS-04.7/RN-05: confirmación con presente=false → 422."""
    h_enc = auth(api, ENC, "VAL", sesiones)
    fid = _foto_activa(tid("ST24079"))[0][0]
    r = api.post(f"/fotografias/{fid}/confirmacion", json={"presente": False}, headers=h_enc)
    assert_err(r, 422, "ERR_PRESENCIA_REQUERIDA")
    assert sql("SELECT estado FROM fotografias WHERE id=%s", (fid,))[0][0] == "CARGADA"


# ------------------------------------------------------------- DS-04.8–9

def test_ds_04_8_formato_gif(api, sesiones):
    """DS-04.8/RN-14: GIF real (formato válido pero no JPG/PNG) → 400."""
    h = auth(api, "estudiante_test", "VAL", sesiones)
    r = _subir(api, h, tid("ST24001"), gif_bytes(), "animacion.gif")
    assert_err(r, 400, "ERR_FOTO_FORMATO_INVALIDO")


def test_ds_04_9_archivo_vacio(api, sesiones):
    """DS-04.9/RN-14: archivo de 0 bytes → 422 formato inválido."""
    h = auth(api, "estudiante_test", "VAL", sesiones)
    r = _subir(api, h, tid("ST24001"), b"", "vacia.png")
    assert_err(r, 422, "ERR_FOTO_FORMATO_INVALIDO")


# --------------------------------------------------------- DS-04.10–12

@pytest.mark.parametrize("tamano,http,code", [
    (MAX_FOTO - 1, 201, None),          # DS-04.10: 5MB-1
    (MAX_FOTO, 201, None),              # DS-04.11: 5MB exactos
    (MAX_FOTO + 1, 400, "ERR_FOTO_TAMANO_EXCEDIDO"),  # DS-04.12
])
def test_ds_04_10_12_tamano_limite(api, sesiones, tamano, http, code):
    """DS-04.10–12/RN-14/AJ-14: borde exacto de FOTO_MAX_MB=5."""
    h = auth(api, "estudiante_test", "VAL", sesiones)
    r = _subir(api, h, tid("ST24001"), foto_bytes("PNG", tamano))
    if code:
        assert_err(r, http, code)
    else:
        assert r.status_code == 201, r.text
        assert r.json()["tamano_bytes"] == tamano


# --------------------------------------------------------- DS-04.13–14

def test_ds_04_13_borrar_sin_vinculo(api, sesiones):
    """DS-04.13/CA-05.3/RN-10: borrar la foto CARGADA de ST24079 → 204."""
    h = auth(api, ENC, "VAL", sesiones)
    tid79 = tid("ST24079")
    fid = _foto_activa(tid79)[0][0]
    r = api.delete(f"/fotografias/{fid}", headers=h)
    assert r.status_code == 204, r.text
    assert sql("SELECT count(*) FROM fotografias WHERE id=%s", (fid,))[0][0] == 0
    assert sql("SELECT count(*) FROM fotografia_archivos WHERE fotografia_id=%s",
               (fid,))[0][0] == 0


def test_ds_04_14_borrar_vinculada(api, sesiones):
    """DS-04.14/RN-10: la foto del carné EM26001 no se puede borrar → 409."""
    h = auth(api, ENC, "VAL", sesiones)
    fid = scalar("SELECT fotografia_id FROM carnes WHERE codigo='EM26001'")
    r = api.delete(f"/fotografias/{fid}", headers=h)
    assert_err(r, 409, "ERR_FOTO_VINCULADA")


# --------------------------------------------------------- DS-04.15–18

def test_ds_04_15_consulta_fallo_almacen(api, sesiones):
    """DS-04.15/EX-1a/EF-10: el almacén de fotos falla → 503."""
    h = auth(api, ENC, "VAL", sesiones)
    fid = foto_activa_confirmada(tid("ST24001"))
    r = api.get(f"/fotografias/{fid}/contenido",
                headers={**h, "X-ST-Fallo": "fotos"})
    assert_err(r, 503, "ERR_FOTOS_NO_DISPONIBLE")


def test_ds_04_16_sustituye_fallo_almacen(api, sesiones):
    """DS-04.16/EX-1a: la subida falla al guardar en el almacén → 503,
    sin foto nueva."""
    h = auth(api, "empleado_test", "VAL", sesiones)
    tid_em = tid("EM24001")
    antes = sql("SELECT count(*) FROM fotografias WHERE titular_id=%s", (tid_em,))[0][0]
    r = _subir(api, h, tid_em, foto_bytes("JPG", 2048), "foto.jpg",
               {"X-ST-Fallo": "fotos"})
    assert_err(r, 503, "ERR_FOTOS_NO_DISPONIBLE")
    assert sql("SELECT count(*) FROM fotografias WHERE titular_id=%s",
               (tid_em,))[0][0] == antes


@pytest.mark.parametrize("esc,code", [
    ("timeout", "ERR_COLECTURIA_NO_DISPONIBLE"),   # DS-04.17
    ("invalido", "ERR_COLECTURIA_NO_DISPONIBLE"),  # DS-04.18
])
def test_ds_04_17_18_colecturia_falla(api, sesiones, esc, code):
    """DS-04.17/18: Colecturía timeout / JSON inválido en la verificación del
    derecho de foto → 503, sin cambios."""
    h = auth(api, "empleado_test", "VAL", sesiones)
    stubs_set({"EM24001": {"colecturia": esc}})
    r = _subir(api, h, tid("EM24001"), foto_bytes("JPG", 2048), "foto.jpg")
    assert_err(r, 503, code)


# --------------------------------------------------------- DS-04.19–22

@pytest.mark.parametrize("modo,code", [
    ("SIN", "ERR_NO_AUTENTICADO"), ("EXP", "ERR_TOKEN_EXPIRADO"),
    ("MAN", "ERR_TOKEN_INVALIDO")])
def test_ds_04_19_21_auth_modos(api, modo, code):
    """DS-04.19–21: consulta de fotos con credencial inválida → 401."""
    r = api.get(f"/titulares/{tid('ST24079')}/fotografias",
                headers=auth(api, ENC, modo))
    assert_err(r, 401, code)


def test_ds_04_22_rol_estudiante_foto_ajena(api, sesiones):
    """DS-04.22/RNF-11: el estudiante consulta fotos de otro titular → 403."""
    r = api.get(f"/titulares/{tid('ST24079')}/fotografias",
                headers=auth(api, "estudiante_test", "VAL", sesiones))
    assert_err(r, 403, "ERR_ACCESO_DENEGADO")
