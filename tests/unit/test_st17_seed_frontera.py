"""ST-17 — CONTRATO DE LA SEMILLA: verifica que los datos deterministas
sembrados por database/seed/seed_data_v2.py existen con los valores frontera que
esperan las demás suites (Acuerdos de la Etapa 2, sección "Datos de prueba").

Nivel: Unitaria (datos). Solo lectura; no requiere rollback pero usa la misma
conexión por test.

Si este suite falla, el seed cambió sin actualizar el documento de la sección
3.3 ni los datasets que dependen de estos registros.
"""

from datetime import date, time

import pytest


@pytest.fixture()
def semilla(cur):
    """Atajo: devuelve el cursor; los tests hacen sus SELECTs directos."""
    return cur


def test_ds_36_01_titulares_cuentas_prueba(semilla):
    """DS-17.1 — existen los 5 titulares de las cuentas del IdP de pruebas."""
    semilla.execute(
        "SELECT c.sub, c.rol, t.identificador, t.tipo, t.estado "
        "FROM cuentas c JOIN titulares t ON t.id=c.titular_id "
        "WHERE c.sub IN ('estudiante_test','docente_test','empleado_test',"
        "'encargado_test','admin_test') ORDER BY c.sub")
    datos = semilla.fetchall()
    esperado = {
        "estudiante_test": ("ESTUDIANTE", "ST24001", "ESTUDIANTE", "ACTIVO"),
        "docente_test":    ("DOCENTE",    "DO24001", "DOCENTE",    "ACTIVO"),
        "empleado_test":   ("EMPLEADO",   "EM24001", "EMPLEADO",   "ACTIVO"),
        "encargado_test":  ("ENCARGADO",  "EN24001", "EMPLEADO",   "ACTIVO"),
        "admin_test":      ("ADMINISTRADOR", "AD24001", "EMPLEADO", "ACTIVO"),
    }
    assert len(datos) == 5
    for sub, rol, ident, tipo, estado in datos:
        r, i, t, e = esperado[sub]
        assert (rol, ident, tipo, estado) == (r, i, t, e)


def test_ds_36_02_titulares_frontera(semilla):
    """DS-17.2 — titulares deterministas de frontera (RN-11, stubs, emisión)."""
    semilla.execute(
        "SELECT identificador, tipo, estado FROM titulares WHERE identificador IN "
        "('EG24069','EG24070','EG24071','EG24072','ST24074','IN24076','ST24075',"
        "'ST24076','ST24077','ST24078','ST24079','ST24080','ST24081','ST24082',"
        "'SC00001','SC00002','ST00003')")
    datos = {r[0]: (r[1], r[2]) for r in semilla.fetchall()}
    assert len(datos) == 17
    assert datos["IN24076"] == ("ESTUDIANTE", "INACTIVO")   # RN-11
    for i in ("EG24069", "EG24070", "EG24071", "EG24072", "ST24074",
              "ST24075", "ST24076", "ST24077", "ST24078", "ST24079", "ST24080",
              "ST24081", "ST24082", "SC00001", "SC00002", "ST00003"):
        assert datos[i] == ("ESTUDIANTE", "ACTIVO"), i


# ---------------------------------------------------------------------------
# DS-17.n — datos académicos frontera (RN-17/RN-18, EF-13)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("ident, calidad, cum, finalizada, cuota", [
    ("EG24069", "EGRESADO", 6.9, True, None),    # EF-13: bajo 7.0 -> sin carta
    ("EG24070", "EGRESADO", 7.0, True, None),    # frontera inferior carta
    ("EG24071", "EGRESADO", 7.1, True, None),
    ("EG24072", "EGRESADO", None, True, None),   # CUM NULL válido (EF-13)
    ("ST24074", "ESTUDIANTE", 9.0, False, None), # estudiante con CUM alto
    ("SC00001", "ESTUDIANTE", 0.0, False, None), # CUM mínimo absoluto
    ("SC00002", "ESTUDIANTE", 10.0, False, None),# CUM máximo absoluto
    ("ST00003", "ESTUDIANTE", 7.7, False, 0.00), # cuota cero (RN-04)
    ("ST24001", "ESTUDIANTE", 8.5, False, 25.00),# cuenta estudiante_test (INT-03)
])
def test_ds_36_03_datos_academicos_frontera(semilla, ident, calidad, cum,
                                            finalizada, cuota):
    """Dataset DS-17.3: calidad/CUM/carrera_finalizada/cuota de cada titular."""
    semilla.execute(
        "SELECT da.calidad, da.cum, da.carrera_finalizada, da.cuota_mensual "
        "FROM datos_academicos da JOIN titulares t ON t.id=da.titular_id "
        "WHERE t.identificador=%s", (ident,))
    row = semilla.fetchone()
    assert row is not None, f"{ident} sin datos_academicos"
    got_cal, got_cum, got_fin, got_cuota = row
    assert got_cal == calidad
    assert (float(got_cum) if got_cum is not None else None) == cum
    assert got_fin == finalizada
    if cuota is not None:
        assert float(got_cuota) == cuota


# ---------------------------------------------------------------------------
# DS-17.n — franjas y citas de cupo (RN-15, PNF-01)
# ---------------------------------------------------------------------------
def _fecha_franjas_fijas(semilla):
    """Fecha de las franjas fijas del seed, localizada por firma y no por
    `hoy + 2`: el seed las crea en `fecha_semilla + 2`, así que buscar por
    fecha relativa a hoy solo funciona durante ~2 días tras sembrar.

    La LLENA es la única franja con cupo_max=1 (las regulares usan
    randint(3,8)), lo que la hace inequívoca sin importar la fecha."""
    semilla.execute("SELECT fecha FROM franjas_atencion WHERE cupo_max = 1")
    rows = semilla.fetchall()
    assert len(rows) == 1, f"se esperaba 1 franja LLENA (cupo_max=1), hay {len(rows)}"
    return rows[0][0]


def test_ds_36_04_franjas_fijas(semilla):
    """DS-17.4 — las dos franjas fijas del seed: LLENA (1/1) y CON_CUPO (5/2)."""
    fecha = _fecha_franjas_fijas(semilla)
    semilla.execute(
        "SELECT hora_inicio, cupo_max, cupos_ocupados FROM franjas_atencion "
        "WHERE fecha=%s ORDER BY hora_inicio", (fecha,))
    rows = {r[0]: (r[1], r[2]) for r in semilla.fetchall()}
    assert rows[time(8, 0)] == (1, 1)     # LLENA: sin cupo para el siguiente POST
    assert rows[time(10, 0)] == (5, 2)    # CON_CUPO: 3 lugares libres


def test_ds_36_05_citas_franjas_fijas(semilla):
    """DS-17.5 — las franjas fijas tienen exactamente 3 citas CONFIRMADA."""
    fecha = _fecha_franjas_fijas(semilla)
    semilla.execute(
        "SELECT c.estado, count(*) FROM citas_foto c "
        "JOIN franjas_atencion f ON f.id=c.franja_id "
        "WHERE f.fecha=%s AND f.hora_inicio IN (%s,%s) GROUP BY c.estado",
        (fecha, time(8, 0), time(10, 0)))
    datos = dict(semilla.fetchall())
    assert datos.get("CONFIRMADA") == 3


# ---------------------------------------------------------------------------
# DS-17.n — carnés deterministas (RN-16, RN-22)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("codigo, estado, venc_relativo", [
    ("EM26001", "EMITIDO", "futuro"),    # renovación -> $5.00 (RN-22)
    ("ST26081", "EMITIDO", "pasado"),    # fecha_vencimiento pasada -> RN-16 sin vigencia
    ("ST26082", "ANULADO", "futuro"),    # documento anulado (historial)
])
def test_ds_36_06_carnes_fijos(semilla, codigo, estado, venc_relativo):
    """Dataset DS-17.6: carnés fijos del seed (vigente/vencido/anulado)."""
    semilla.execute(
        "SELECT c.estado, c.fecha_vencimiento, c.tipo_tramite, c.monto_derecho "
        "FROM carnes c WHERE c.codigo=%s", (codigo,))
    row = semilla.fetchone()
    assert row is not None, f"carné {codigo} no existe"
    est, venc, tram, monto = row
    assert est == estado
    assert tram == "EMISION"
    assert float(monto) == 0.00
    if venc_relativo == "pasado":
        assert venc < date.today()
    else:
        assert venc > date.today()


# ---------------------------------------------------------------------------
# DS-17.n — servicios, fotos de escenario y volumetría
# ---------------------------------------------------------------------------
def test_ds_36_07_clientes_servicio(semilla):
    """DS-17.7 — clientes de servicio del acuerdo con su flag activo."""
    semilla.execute("SELECT nombre, activo FROM clientes_servicio ORDER BY nombre")
    datos = dict(semilla.fetchall())
    assert datos == {"biblioteca_test": True, "colecturia_test": True,
                     "proceso_grado_test": True, "servicio_revocado_test": False}


def test_ds_36_08_fotos_escenarios(semilla):
    """DS-17.8 — ST24079 con foto CARGADA sin confirmar; ST24080 CONFIRMADA."""
    semilla.execute(
        "SELECT t.identificador, f.estado, f.es_activa FROM fotografias f "
        "JOIN titulares t ON t.id=f.titular_id "
        "WHERE t.identificador IN ('ST24079','ST24080') ORDER BY t.identificador")
    datos = semilla.fetchall()
    assert ("ST24079", "CARGADA", True) in datos
    assert ("ST24080", "CONFIRMADA", True) in datos


def test_ds_36_09_volumetria(semilla):
    """DS-17.9 — la volumetría sembrada coincide con la tabla del documento 3.3."""
    esperado = {
        "titulares": 1500, "clientes_servicio": 4,
        "datos_academicos": 1000, "franjas_atencion": 153, "citas_foto": 600,
        "carnes": 883, "bitacora_auditoria": 15000,
    }
    for tabla, n in esperado.items():
        semilla.execute(f"SELECT count(*) FROM {tabla}")
        got = semilla.fetchone()[0]
        assert got == n, f"{tabla}: {got} != {n}"
    # cuentas: una por titular + staff_test + las de personal del IdP (su número
    # depende de OIDC_CUENTAS_JSON / Keycloak, por eso no se fija el total).
    semilla.execute("SELECT count(*), count(DISTINCT titular_id) FROM cuentas WHERE titular_id IS NOT NULL")
    assert tuple(semilla.fetchone()) == (1500, 1500)
    semilla.execute("SELECT count(*) FROM cuentas WHERE sub = 'staff_test'")
    assert semilla.fetchone()[0] == 1
    # fotos y archivos van juntos (1:1)
    semilla.execute("SELECT (SELECT count(*) FROM fotografias), "
                    "(SELECT count(*) FROM fotografia_archivos)")
    n_fotos, n_arch = semilla.fetchone()
    assert n_fotos == n_arch and n_fotos > 1000
    semilla.execute("SELECT count(*) FROM cartas_egresado")
    assert semilla.fetchone()[0] > 0
