"""Chequeo de conformidad de integración (checklist §6 del manual, ejecutable).

Tres bloques, cada uno responde una pregunta distinta:
  ofrecidas   ¿Nuestras APIs INT-03/05/08 cumplen el contrato con cada svc_*?
  consumidas  ¿Las APIs de los otros grupos cumplen el contrato que consume
              nuestro cliente real (INT-01/02/06/07)?  Corre DENTRO de app1,
              con las mismas URLs/tokens/red que usará la app.
  catalogo    ¿Los códigos guardados en la BD existen en el catálogo del grupo?
              (la migración de códigos es una decisión pendiente del corte a REAL)

`ensayo` ejecuta todo contra el mock (docker-compose.mock.yml) sin tocar el
.env: sirve para probar el corte a REAL antes de que los grupos entreguen.
"""
import json
import time
from datetime import datetime
from pathlib import Path

from . import core, readiness, stack
from .core import APP_ENV, DEPLOY, ROOT, SVC_CREDS

REPORTES = ROOT / "reportes"
SONDA = Path(__file__).with_name("_sonda_cliente.py")
# URLs del mock de los sistemas externos (docker-compose.mock.yml).
MOCK_URLS = {
    "IDENTIDAD_CUENTAS_API_URL": "http://mock-externos:8099/identidad",
    "CATALOGOS_API_URL": "http://mock-externos:8099/catalogos",
    "COLECTURIA_API_URL": "http://mock-externos:8099/colecturia",
    "BIBLIOTECA_API_URL": "http://mock-externos:8099/biblioteca",
}
MOCK_TOKENS = ["IDENTIDAD_API_TOKEN", "CATALOGOS_API_TOKEN", "COLECTURIA_API_TOKEN",
               "BIBLIOTECA_API_TOKEN"]
SERVICIOS = frozenset({"IDENTIDAD", "CATALOGOS", "COLECTURIA", "BIBLIOTECA"})


class Informe:
    """Acumulador de resultados del chequeo; al final genera un .md en reportes/."""

    def __init__(self, log=print):
        self.log, self.filas = log, []

    def add(self, bloque, ident, nombre, ok, detalle=""):
        """ok: True = conforme, False = no conforme, None = omitida."""
        self.filas.append((bloque, ident, nombre, ok, detalle))
        icono = "✓" if ok else ("–" if ok is None else "✗")
        self.log(f"  {icono} [{ident}] {nombre}" + (f" — {detalle}" if detalle and not ok else ""))

    @property
    def fallos(self):
        """Solo las filas NO conformes (las omitidas no cuentan como fallo)."""
        return [f for f in self.filas if f[3] is False]

    def markdown(self, titulo):
        """Tabla Markdown del informe completo."""
        ok = sum(1 for f in self.filas if f[3])
        out = [f"# {titulo}", "",
               f"- Fecha: {datetime.now().isoformat(timespec='seconds')}",
               f"- Commit: `{core.git_commit() or 'n/d'}`",
               f"- Resultado: **{ok} conformes, {len(self.fallos)} no conformes, "
               f"{sum(1 for f in self.filas if f[3] is None)} omitidas**", "",
               "| Bloque | Integración | Prueba | Resultado | Detalle |", "|---|---|---|---|---|"]
        for bloque, ident, nombre, estado, detalle in self.filas:
            res = "CONFORME" if estado else ("OMITIDA" if estado is None else "**NO CONFORME**")
            out.append(f"| {bloque} | {ident} | {nombre} | {res} | "
                       f"{str(detalle).replace('|', '/').replace(chr(10), ' ')} |")
        return "\n".join(out) + "\n"


def credenciales_svc():
    """{nombre: svc_…} del archivo local generado por el seed."""
    out = {}
    try:
        for linea in SVC_CREDS.read_text(encoding="utf-8").splitlines():
            if "=" in linea and not linea.startswith("#"):
                k, v = linea.split("=", 1)
                out[k.strip()] = v.split()[0] if v.split() else ""
    except OSError:
        pass
    return out


def _campos(data, esquema):
    """'' si `data` tiene cada campo con el tipo esperado; si no, el motivo."""
    if not isinstance(data, dict):
        return "la respuesta no es un objeto JSON"
    for campo, tipos in esquema.items():
        if campo not in data:
            return f"falta el campo `{campo}`"
        if not isinstance(data[campo], tipos) or (isinstance(data[campo], bool) and bool not in
                                                  (tipos if isinstance(tipos, tuple) else (tipos,))):
            return f"`{campo}` tiene tipo {type(data[campo]).__name__}"
    return ""


def ofrecidas(inf, base=None, identificador="ST24001"):
    """INT-03/05/08 con cada credencial svc_* + casos negativos."""
    base = (base or core.base_url()).rstrip("/") + "/api/v1"
    creds = credenciales_svc()
    if not creds:
        inf.add("ofrecidas", "svc_*", "credenciales de servicio", False,
                f"no existe {SVC_CREDS.relative_to(ROOT)} — ejecuta `ops seed` o copia las credenciales")
        return
    rc, codigo = stack._psql("SELECT codigo FROM carnes WHERE estado='EMITIDO' "
                             "AND fecha_vencimiento >= CURRENT_DATE ORDER BY codigo LIMIT 1",
                             log=lambda m: None)
    num, nulo = (int, float), type(None)
    casos = [
        ("INT-03", "colecturia_test", f"/estudiantes/{identificador}/cuota-mensual",
         {"identificador": str, "cuota_mensual": num, "calidad": str, "cum": (*num, nulo)}),
        ("INT-05", "proceso_grado_test", f"/estudiantes/{identificador}/datos-academicos",
         {"identificador": str, "calidad": str, "cum": (*num, nulo), "carrera_finalizada": bool}),
    ]
    if rc == 0 and codigo:
        casos.append(("INT-08", "biblioteca_test", f"/carnes/{codigo}/vigencia",
                      {"codigo": str, "estado": str, "fecha_emision": (str, nulo),
                       "fecha_vencimiento": (str, nulo), "vigente": bool}))
    else:
        inf.add("ofrecidas", "INT-08", "vigencia de carné", None, "no hay carné EMITIDO vigente en la BD")
    for ident, svc, ruta, esquema in casos:
        tok = creds.get(svc)
        if not tok:
            inf.add("ofrecidas", ident, f"GET {ruta}", False,
                    f"sin credencial {svc} — ejecuta `ops seed --si` o completa {core.SVC_CREDS.name}")
            continue
        st, data, _ = core.http_json(base + ruta, headers={"Authorization": f"Bearer {tok}"})
        problema = f"HTTP {st}" if st != 200 else _campos(data, esquema)
        inf.add("ofrecidas", ident, f"GET {ruta} ({svc})", not problema, problema)
        st, _, _ = core.http_json(base + ruta)
        inf.add("ofrecidas", ident, "sin credencial → 401", st == 401, f"HTTP {st}")
        st, _, _ = core.http_json(base + ruta, headers={"Authorization": "Bearer svc_invalida_x"})
        inf.add("ofrecidas", ident, "credencial inválida → 401/403", st in (401, 403), f"HTTP {st}")
        rev = creds.get("servicio_revocado_test")
        if rev:
            st, _, _ = core.http_json(base + ruta, headers={"Authorization": f"Bearer {rev}"})
            inf.add("ofrecidas", ident, "credencial revocada → 401/403", st in (401, 403), f"HTTP {st}")
    tok = creds.get("colecturia_test")
    if tok:
        st, _, _ = core.http_json(base + "/estudiantes/NOEXISTE999/cuota-mensual",
                                  headers={"Authorization": f"Bearer {tok}"})
        inf.add("ofrecidas", "INT-03", "identificador inexistente → 404", st == 404, f"HTTP {st}")
    # INT-08 solo admite la credencial de BIBLIOTECA (RN-21): con otra se
    # obtiene 403 antes de llegar al 404 por código inexistente.
    tok_bib = creds.get("biblioteca_test")
    if tok_bib:
        st, _, _ = core.http_json(base + "/carnes/NOEXISTE999/vigencia",
                                  headers={"Authorization": f"Bearer {tok_bib}"})
        inf.add("ofrecidas", "INT-08", "código inexistente → 404", st == 404, f"HTTP {st}")


def _servicios_activos(solo_activas=False):
    """Devuelve los servicios que debe ejercer la sonda.

    El modo histórico de ``check`` audita el corte global a REAL y conserva
    todos los servicios. ``--activas`` respeta la selección gradual del .env,
    de modo que un proveedor temporalmente en STUB no contamine el informe.
    """
    if not solo_activas:
        return SERVICIOS
    env = core.parse_env(APP_ENV)
    if env.get("INTEGRACION_MODO", "STUB").upper() == "REAL":
        return SERVICIOS
    return {s.strip().upper() for s in env.get("INTEGRACION_MODO_REAL", "").split(",")
            if s.strip()}


def consumidas(inf, overrides=None, escrituras=False, activas=False,
               identificador="ST24001"):
    """Ejecuta la sonda en app1 forzando INTEGRACION_MODO=REAL solo para ese
    proceso (la app en marcha no cambia de modo). Devuelve el catálogo leído."""
    servicios = _servicios_activos(activas)
    if activas:
        env = {"INTEGRACION_MODO": "STUB",
               "INTEGRACION_MODO_REAL": ",".join(sorted(servicios)),
               "SONDA_ACTIVAS": ",".join(sorted(servicios)),
               "SONDA_IDENTIFICADOR": identificador,
               "SONDA_ESCRITURAS": "1" if escrituras else "0", **(overrides or {})}
    else:
        env = {"INTEGRACION_MODO": "REAL", "SONDA_ACTIVAS": ",".join(sorted(SERVICIOS)),
               "SONDA_IDENTIFICADOR": identificador,
               "SONDA_ESCRITURAS": "1" if escrituras else "0", **(overrides or {})}
    args = core.compose() + ["exec", "-T"]
    for k, v in env.items():
        args += ["-e", f"{k}={v}"]
    rc, out, err = core.capture(args + ["app1", "python", "-"], cwd=DEPLOY, timeout=300,
                                input_bytes=SONDA.read_bytes())
    catalogo = None
    for linea in out.decode("utf-8", "replace").splitlines():
        try:
            d = json.loads(linea)
        except ValueError:
            continue
        if "catalogo" in d:
            catalogo = d["catalogo"]
        elif "id" in d:
            inf.add("consumidas", d["id"], d["nombre"], d["ok"], d.get("detalle", ""))
    if rc != 0:
        inf.add("consumidas", "sonda", "ejecución en app1", False, err.strip()[-300:])
    return catalogo


def catalogo_vs_bd(inf, catalogo):
    """Códigos de adscripción guardados en `titulares` que NO existen en el
    catálogo del grupo: cuantifica la migración pendiente del corte a REAL."""
    if not catalogo or not catalogo.get("facultades"):
        inf.add("catalogo", "INT-07", "códigos de la BD vs catálogo", None, "no se pudo leer el catálogo")
        return
    rc, out = stack._psql("SELECT facultad_codigo, COALESCE(carrera_codigo,''), count(*) FROM titulares "
                          "GROUP BY 1,2", log=lambda m: None)
    if rc != 0:
        inf.add("catalogo", "INT-07", "códigos de la BD vs catálogo", None, "no se pudo consultar la BD")
        return
    facs = set(catalogo["facultades"])
    total = fac_malas = car_malas = 0
    ejemplos_f, ejemplos_c = set(), set()
    for linea in out.splitlines():
        f, c, n = linea.split("|")
        n = int(n)
        total += n
        if f.upper() not in facs:
            fac_malas += n
            ejemplos_f.add(f)
        elif c and c.upper() not in catalogo.get("carreras", {}).get(f.upper(), []):
            car_malas += n
            ejemplos_c.add(f"{f}/{c}")
    inf.add("catalogo", "INT-07", f"facultad_codigo de {total} titulares existe en el catálogo",
            fac_malas == 0, f"{fac_malas} titulares con facultad fuera de catálogo "
            f"(p. ej. {', '.join(sorted(ejemplos_f)[:6])}) — requiere migración de códigos")
    inf.add("catalogo", "INT-07", "carrera_codigo existe bajo su facultad",
            car_malas == 0, f"{car_malas} titulares con carrera fuera de catálogo "
            f"(p. ej. {', '.join(sorted(ejemplos_c)[:6])}) — requiere migración de códigos")


def _guardar(inf, titulo, log):
    """Escribe el informe markdown en reportes/ y devuelve la ruta."""
    REPORTES.mkdir(exist_ok=True)
    ruta = REPORTES / f"integracion-{datetime.now().strftime('%Y-%m-%d_%H%M%S')}.md"
    ruta.write_text(inf.markdown(titulo), encoding="utf-8")
    log(f"Informe: {ruta.relative_to(ROOT)}")
    return ruta


def check(log=print, bloques=("ofrecidas", "consumidas", "catalogo"), escrituras=False,
          overrides=None, titulo="Conformidad de integración — TPI115 carné", guardar=True,
          activas=False, identificador="ST24001"):
    """Ejecuta los bloques pedidos. True si no hay ninguna no conformidad."""
    if not stack.docker_listo(log):
        return False
    inf = Informe(log)
    if "ofrecidas" in bloques:
        log("== APIs que ofrecemos (INT-03/05/08) ==")
        ofrecidas(inf)
    catalogo = None
    if "consumidas" in bloques:
        log("== APIs que consumimos (INT-01/02/06/07), cliente real desde app1 ==")
        env = {**core.parse_env(APP_ENV), **(overrides or {})}
        modo_objetivo = None if activas else "REAL"
        faltan = [h for h in readiness.evaluar(env, modo_objetivo) if h[0] == readiness.ERROR
                  and h[1] not in readiness.OIDC_VARS]
        for _, var, msg in faltan:
            inf.add("consumidas", var, "configuración", False, msg)
        catalogo = consumidas(inf, overrides, escrituras, activas=activas,
                              identificador=identificador)
    if "catalogo" in bloques:
        log("== Códigos de adscripción en la BD vs catálogo del grupo ==")
        if activas and "CATALOGOS" not in _servicios_activos(True):
            inf.add("catalogo", "INT-07", "códigos de la BD vs catálogo",
                    None, "omitido: CATALOGOS no está activo")
        else:
            catalogo_vs_bd(inf, catalogo)
    if guardar:
        _guardar(inf, titulo, log)
    n = len(inf.fallos)
    log(f"{'✓' if not n else '✗'} {sum(1 for f in inf.filas if f[3])} conformes, {n} no conformes")
    return n == 0


def ensayo(log=print, escrituras=True):
    """Ensayo general del corte a REAL contra el mock de los otros grupos.
    No modifica deploy/env/.env ni el modo de la app en marcha."""
    if not stack.up(mock=True, log=log):
        return False
    token = core.env_get(core.ENV_FILE, "MOCK_TOKEN", "mock-token")
    overrides = {**MOCK_URLS, **{k: token for k in MOCK_TOKENS}}
    # INT-06 del mock vive en memoria: reiniciarlo deja el alta de prueba repetible.
    core.run(core.compose() + ["restart", "mock-externos"], cwd=DEPLOY, log=log, quiet=True)
    for _ in range(20):
        if core.capture(core.compose() + ["exec", "-T", "app1", "python", "-c",
                        "import httpx,sys;sys.exit(0 if httpx.get('http://mock-externos:8099/health',timeout=2).status_code==200 else 1)"],
                        cwd=DEPLOY, timeout=20)[0] == 0:
            break
        time.sleep(1)
    else:
        log("✗ el mock no respondió en la red interna")
        return False
    return check(log=log, escrituras=escrituras, overrides=overrides,
                 titulo="ENSAYO de integración contra el mock (no son los sistemas reales)")
