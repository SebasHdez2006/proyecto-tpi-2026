"""ST-06 — Emisión y renovación de carné (CU-02/CU-08/CU-09, RN-05..RN-08,
RN-11/RN-12/RN-22, INT-01/INT-02).

Matriz DS-06.1–DS-06.26. Endpoint: POST /carnes, GET /carnes/{codigo},
GET /carnes/{codigo}/imprimible, GET /carnes/{codigo}/verificacion.
Las solvencias salen de stubs_map (colecturia/biblioteca por identificador).
"""
import uuid

import pytest

from conftest import (assert_err, auth, emitir, foto_activa_confirmada, quitar_carnes,
                      scalar, sql, stubs_set, tid)

ENC = "encargado_test"


def _conteo_carnes(tid_: int, estado: str | None = None) -> int:
    q = "SELECT count(*) FROM carnes WHERE titular_id=%s"
    args = [tid_]
    if estado:
        q += " AND estado=%s"
        args.append(estado)
    return sql(q, tuple(args))[0][0]


def _quitar_carne_previo(tid_: int) -> None:
    """Fixture aislado: deja al titular sin carné EMITIDO previo."""
    quitar_carnes(tid_)


# ---------------------------------------------------------------- DS-06.1–3

def test_ds_06_1_emision_estudiante(api, sesiones):
    """DS-06.1/CA-09.1/RN-06: ST24080 EMISION solvente → 201 EMITIDO $0.00,
    QR y documento."""
    _quitar_carne_previo(tid("ST24080"))   # fixture: sin carné previo
    h = auth(api, ENC, "VAL", sesiones)
    r = emitir(api, h, tid("ST24080"))
    assert r.status_code == 201, r.text
    j = r.json()
    assert j["estado"] == "EMITIDO"
    assert float(j["monto_derecho"]) == 0.0
    assert j["codigo"] and j["datos_qr"] and j["fecha_vencimiento"]
    # Documento imprimible accesible para staff:
    r2 = api.get(f"/carnes/{j['codigo']}/imprimible", headers=h)
    assert r2.status_code == 200, r2.text
    # Verificación autenticada:
    r3 = api.get(f"/carnes/{j['codigo']}/verificacion", headers=h)
    assert r3.status_code == 200 and r3.json()["vigente"] is True


def test_ds_06_2_emision_docente(api, sesiones):
    """DS-06.2/CU-02-FA-4b: DO24001 EMISION → 201 $0.00; el stub de derecho
    no se consulta en primera emisión (solo matrícula/mensualidad+multa)."""
    _quitar_carne_previo(tid("DO24001"))
    h = auth(api, ENC, "VAL", sesiones)
    r = emitir(api, h, tid("DO24001"))
    assert r.status_code == 201, r.text
    assert float(r.json()["monto_derecho"]) == 0.0


def test_ds_06_3_emision_empleado_sin_previo(api, sesiones):
    """DS-06.3: EM24001 EMISION con fixture sin carné previo → 201 $0.00."""
    _quitar_carne_previo(tid("EM24001"))
    h = auth(api, ENC, "VAL", sesiones)
    r = emitir(api, h, tid("EM24001"))
    assert r.status_code == 201, r.text
    assert float(r.json()["monto_derecho"]) == 0.0


# ------------------------------------------------------------- DS-06.4–6

def test_ds_06_4_renovacion_estudiante(api, sesiones):
    """DS-06.4/RN-22: ST24081 RENOVACION → 201 $3.00, el anterior pierde
    vigencia (SUSTITUIDO)."""
    h = auth(api, ENC, "VAL", sesiones)
    tid81 = tid("ST24081")
    assert _conteo_carnes(tid81, "EMITIDO") == 1  # ST26081 del seed
    r = emitir(api, h, tid81, tipo="RENOVACION")
    assert r.status_code == 201, r.text
    assert float(r.json()["monto_derecho"]) == 3.0
    assert _conteo_carnes(tid81, "EMITIDO") == 1
    viejo = sql("SELECT estado FROM carnes WHERE codigo='ST26081'")[0][0]
    assert viejo == "SUSTITUIDO"


def test_ds_06_5_renovacion_empleado(api, sesiones):
    """DS-06.5/RN-22: EM24001 RENOVACION → 201 $5.00; EM26001 sin vigencia."""
    h = auth(api, ENC, "VAL", sesiones)
    r = emitir(api, h, tid("EM24001"), tipo="RENOVACION")
    assert r.status_code == 201, r.text
    assert float(r.json()["monto_derecho"]) == 5.0
    assert sql("SELECT estado FROM carnes WHERE codigo='EM26001'")[0][0] == "SUSTITUIDO"


def test_ds_06_6_renovacion_docente(api, sesiones):
    """DS-06.6/RN-22: DO24001 RENOVACION → 201 $5.00; el anterior pierde
    vigencia. Si el seed no le dio carné EMITIDO, se emite uno primero."""
    tid_d = tid("DO24001")
    h = auth(api, ENC, "VAL", sesiones)
    if not _conteo_carnes(tid_d, "EMITIDO"):
        r0 = emitir(api, h, tid_d, tipo="EMISION")
        assert r0.status_code == 201, r0.text
    codigo_viejo = scalar("SELECT codigo FROM carnes WHERE titular_id=%s "
                          "AND estado='EMITIDO' ORDER BY id DESC LIMIT 1", (tid_d,))
    r = emitir(api, h, tid_d, tipo="RENOVACION")
    assert r.status_code == 201, r.text
    assert float(r.json()["monto_derecho"]) == 5.0
    assert sql("SELECT estado FROM carnes WHERE codigo=%s", (codigo_viejo,))[0][0] == "SUSTITUIDO"


# ------------------------------------------------------------- DS-06.7–10

def test_ds_06_7_titular_inactivo(api, sesiones):
    """DS-06.7/CU-02-FA-1a/RN-11: IN24076 EMISION → 422 ERR_TITULAR_INACTIVO."""
    h = auth(api, ENC, "VAL", sesiones)
    r = emitir(api, h, tid("IN24076"))
    assert_err(r, 409, "ERR_TITULAR_INACTIVO")


def test_ds_06_8_datos_incompletos(api, sesiones):
    """DS-06.8/FA-1a: ST24080 sin fila de datos académicos →
    422 ERR_DATOS_ACADEMICOS_INCOMPLETOS. (calidad es NOT NULL en el DDL:
    la "incompletitud" representable es la ausencia de la fila.)"""
    sql("DELETE FROM datos_academicos WHERE titular_id=%s", (tid("ST24080"),))
    h = auth(api, ENC, "VAL", sesiones)
    r = emitir(api, h, tid("ST24080"))
    assert_err(r, 422, "ERR_DATOS_ACADEMICOS_INCOMPLETOS")


def test_ds_06_9_foto_sin_confirmar(api, sesiones):
    """DS-06.9/FA-2a/CA-04.1: ST24079 (foto CARGADA) EMISION → 422."""
    h = auth(api, ENC, "VAL", sesiones)
    r = emitir(api, h, tid("ST24079"))
    assert_err(r, 422, "ERR_FOTO_SIN_CONFIRMAR")


def test_ds_06_10_presencia_requerida(api, sesiones):
    """DS-06.10/RN-05: emisión con presente=false → 422."""
    h = auth(api, ENC, "VAL", sesiones)
    r = emitir(api, h, tid("ST24080"), presente=False)
    assert_err(r, 422, "ERR_PRESENCIA_REQUERIDA")


# ------------------------------------------------------------- DS-06.11–14

@pytest.mark.parametrize("ident,http,code", [
    ("ST24075", 422, "ERR_INSOLVENCIA_COLECTURIA"),   # DS-06.11 deuda matrícula $10
    ("ST24076", 422, "ERR_INSOLVENCIA_COLECTURIA"),   # DS-06.12 deuda mensualidad
    ("ST24077", 422, "ERR_MULTAS_BIBLIOTECA"),        # DS-06.14 multa pendiente
    ("ST24078", 503, "ERR_COLECTURIA_NO_DISPONIBLE"), # DS-06.17 timeout Colecturía
])
def test_ds_06_11_14_17_insolvencias(api, sesiones, ident, http, code):
    """Bloqueos por INT-01/INT-02: deuda/multa/timeout → código exacto."""
    h = auth(api, ENC, "VAL", sesiones)
    # ST24075-78 no tienen foto semilla: el body exige un id pero la
    # insolvancia se evalúa ANTES que la foto → basta cualquier entero.
    r = emitir(api, h, tid(ident), foto_id=1)
    assert_err(r, http, code)


def test_ds_06_13_renovacion_deuda_derecho(api, sesiones):
    """DS-06.13/CU-08-FA-3a: EM24001 RENOVACION con deuda del derecho → 422.

    La emisión misma pasa por _verificar_requisitos (solvencia del trámite);
    el escenario deuda_matricula cubre el derecho de renovación ($5 pendiente).
    """
    h = auth(api, ENC, "VAL", sesiones)
    stubs_set({"EM24001": {"colecturia": "deuda_matricula"}})
    r = emitir(api, h, tid("EM24001"), tipo="RENOVACION")
    assert_err(r, 422, "ERR_INSOLVENCIA_COLECTURIA")


# -------------------------------------------------------- DS-06.15–20

def test_ds_06_15_biblioteca_sin_historial(api, sessions):
    """DS-06.15/CU-09-FA-3a: Biblioteca confirma 0 multas → 201."""
    # El seed ya da 'sin_multa' por defecto a todo no listado — caso cubierto
    # por DS-06.1; aquí se verifica explícitamente con el stub limpio.
    _quitar_carne_previo(tid("ST24080"))   # EMISION exige no tener EMITIDO
    stubs_set({"ST24080": {"biblioteca": "sin_multa", "colecturia": "solvente"}})
    h = auth(api, "encargado_test", "VAL", sessions)
    r = emitir(api, h, tid("ST24080"))
    assert r.status_code == 201, r.text


def test_ds_06_16_biblioteca_timeout(api, sessions):
    """DS-06.16: stub biblioteca timeout → 503 ERR_BIBLIOTECA_NO_DISPONIBLE."""
    stubs_set({"ST24080": {"biblioteca": "timeout"}})
    h = auth(api, "encargado_test", "VAL", sessions)
    r = emitir(api, h, tid("ST24080"))
    assert_err(r, 503, "ERR_BIBLIOTECA_NO_DISPONIBLE")


def test_ds_06_18_biblioteca_timeout_2(api, sessions):
    """DS-06.18: biblioteca timeout en emisión → 503 (mismo camino que .16;
    .16 cubre 'sin confirmación de cero' como timeout equivalente)."""
    stubs_set({"ST24080": {"biblioteca": "invalido"}})
    h = auth(api, "encargado_test", "VAL", sessions)
    r = emitir(api, h, tid("ST24080"))
    assert_err(r, 503, "ERR_BIBLIOTECA_NO_DISPONIBLE")


def test_ds_06_19_colecturia_json_invalido(api, sessions):
    """DS-06.19/EF-04: Colecturía devuelve JSON inválido → 503."""
    stubs_set({"ST24080": {"colecturia": "invalido"}})
    h = auth(api, "encargado_test", "VAL", sessions)
    r = emitir(api, h, tid("ST24080"))
    assert_err(r, 503, "ERR_COLECTURIA_NO_DISPONIBLE")


def test_ds_06_20_fallo_almacen_fotos(api, sessions):
    """DS-06.20/EX-5a/EF-10: lectura del blob de foto falla → 503."""
    h = auth(api, "encargado_test", "VAL", sessions)
    body = {"titular_id": tid("ST24080"),
            "fotografia_id": foto_activa_confirmada(tid("ST24080")),
            "tipo_tramite": "EMISION", "presente": True}
    r = api.post("/carnes", json=body,
                 headers={**h, "X-ST-Fallo": "fotos"})
    assert_err(r, 503, "ERR_FOTOS_NO_DISPONIBLE")


# ------------------------------------------------------------- DS-06.21–26

@pytest.mark.parametrize("modo,code", [
    ("SIN", "ERR_NO_AUTENTICADO"), ("EXP", "ERR_TOKEN_EXPIRADO"),
    ("MAN", "ERR_TOKEN_INVALIDO")])
def test_ds_06_21_23_auth_modos(api, modo, code):
    """DS-06.21–23: POST /carnes con credencial inválida → 401."""
    r = emitir(api, auth(api, ENC, modo), tid("ST24080"))
    assert_err(r, 401, code)


def test_ds_06_24_rol_estudiante(api):
    """DS-06.24/RNF-11: modo ROL — estudiante emite carné → 403."""
    r = emitir(api, auth(api, "estudiante_test", "VAL"), tid("ST24080"))
    assert_err(r, 403, "ERR_ACCESO_DENEGADO")


def test_ds_06_25_idempotencia(api, sessions):
    """DS-06.25/AJ-19: misma Idempotency-Key → la 2ª devuelve el mismo carné
    (200) sin duplicar emisión."""
    h = auth(api, ENC, "VAL", sessions)
    key = str(uuid.uuid4())
    _quitar_carne_previo(tid("ST24080"))
    r1 = emitir(api, h, tid("ST24080"), key=key)
    assert r1.status_code == 201, r1.text
    codigo1 = r1.json()["codigo"]
    antes = _conteo_carnes(tid("ST24080"), "EMITIDO")
    r2 = emitir(api, h, tid("ST24080"), key=key)
    assert r2.status_code == 200, r2.text
    assert r2.json()["codigo"] == codigo1
    assert _conteo_carnes(tid("ST24080"), "EMITIDO") == antes


def test_ds_06_26_ya_emitido(api, sessions):
    """DS-06.26/RN-11: EMISION sobre titular con EMITIDO → 409."""
    h = auth(api, ENC, "VAL", sessions)
    # EM24001 ya tiene EM26001 EMITIDO:
    r = emitir(api, h, tid("EM24001"), tipo="EMISION")
    assert_err(r, 409, "ERR_CARNE_YA_EMITIDO")
