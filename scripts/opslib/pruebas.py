"""Cadena de pruebas (checklist pre-commit de docs/pruebas/devs-pruebas.md).

pytest corre en un contenedor efímero de la imagen del backend, dentro de la
red del stack: no hace falta Python con dependencias ni puertos publicados en
el host. Con `local=True` (CI) usa el Python del host."""
import importlib.util
import os
import shutil
import sys
import tempfile
from pathlib import Path

from . import core, stack
from .core import DEPLOY, ROOT

FRONTEND = ROOT / "frontend"
PYTEST = "pytest==8.3.4"


def _npm():
    """Ruta de npm (npm.cmd en Windows)."""
    return shutil.which("npm") or shutil.which("npm.cmd")


def _node_modules(log):
    """Asegura frontend/node_modules (npm ci si falta)."""
    if (FRONTEND / "node_modules").is_dir():
        return True
    if not _npm():
        log("✗ falta Node.js (npm) — instalar Node 20+")
        return False
    return core.run([_npm(), "ci"], cwd=FRONTEND, log=log, timeout=900) == 0


def build(log=print):
    """npm run build del frontend (vite)."""
    return _node_modules(log) and core.run([_npm(), "run", "build"], cwd=FRONTEND, log=log) == 0


def vitest(log=print):
    """Tests unitarios del frontend (npm test → vitest)."""
    return _node_modules(log) and core.run([_npm(), "test"], cwd=FRONTEND, log=log) == 0


def contraste(log=print):
    """Pares de contraste WCAG de tokens.css (script node)."""
    node = shutil.which("node")
    if not node:
        log("✗ falta Node.js")
        return False
    return core.run([node, "tests/ui/contraste.mjs"], cwd=ROOT, log=log) == 0


def ui(log=print, suites=()):
    """Regresión de UI con Playwright local (tests/ui/run.mjs)."""
    node = shutil.which("node")
    if not node or not _node_modules(log):
        return False
    if not (FRONTEND / "dist" / "index.html").exists() and not build(log):
        return False
    return core.run([node, "tests/ui/run.mjs", *suites], cwd=ROOT, log=log, timeout=900) == 0


def _pytest_contenedor(rutas, env, log):
    """pytest dentro de un contenedor efímero de la imagen app1 (red del
    stack, sin deps en el host). Monta el repo read-only en /repo."""
    args = core.compose() + ["run", "--rm", "--no-deps", "-T", "-v", f"{ROOT}:/repo:ro", "-w", "/repo"]
    for k, v in env.items():
        args += ["-e", f"{k}={v}"]
    cmd = (f"pip install -q --disable-pip-version-check --root-user-action=ignore {PYTEST} && "
           f"python -m pytest -p no:cacheprovider -q {' '.join(rutas)}")
    return core.run(args + ["app1", "sh", "-c", cmd], cwd=DEPLOY, log=stack._sin_claves(log),
                    timeout=1800) == 0


def api(log=print, local=False):
    """tests/api: TestClient con dependencias simuladas (no necesita BD)."""
    # Entorno neutro: sin IdP ni sistemas externos, sea cual sea el .env del stack.
    env = {"INTEGRACION_MODO": "STUB", "APP_ENTORNO": "PRUEBAS",
           "APP_ENV_MODE": "INTRANET", "AUTH_ISSUER": "",
           "AUTH_JWKS_URL": "", "IDENTIDAD_API_URL": "", "IDENTIDAD_CUENTAS_API_URL": "",
           "CATALOGOS_API_URL": ""}
    if local:
        return core.run([sys.executable, "-m", "pytest", "tests/api", "-q"], cwd=ROOT,
                        env_extra=env, log=log) == 0
    return _pytest_contenedor(["tests/api"], env, log)


def unit(log=print, local=False):
    """tests/unit: DDL y reglas contra PostgreSQL migrado y sembrado."""
    if local:
        if not (os.environ.get("TEST_DATABASE_URL") or os.environ.get("DATABASE_URL")):
            log("– tests/unit omitidas: TEST_DATABASE_URL no definida")
            return True
        return core.run([sys.executable, "-m", "pytest", "tests/unit", "-q"], cwd=ROOT, log=log) == 0
    env = {"TEST_DATABASE_URL": stack.app_user_url(),
           "TEST_MIGRADOR_DATABASE_URL": stack.migrador_url(driver="postgresql")}
    ok = _pytest_contenedor(["tests/unit"], env, log)
    if not ok:
        log("  nota: tests/unit comprueba la volumetría del seed; si la BD tiene datos "
            "posteriores (smoke, uso manual), re-siembra con `ops seed --si` y repite")
    return ok


def smoke(log=print, base=None):
    """tests/e2e/smoke_e2e.sh contra app1 (requiere `up --dev` y seed)."""
    base = base or "http://localhost:8001/api/v1"
    bash = shutil.which("bash")
    if not bash or not shutil.which("curl"):
        log("✗ el smoke necesita bash y curl (en Windows: Git Bash)")
        return False
    if not core.http_ok(f"{base}/health", retries=3, delay=3):
        log(f"✗ {base} no responde — el smoke necesita el override dev: `ops up --dev`")
        return False
    app = core.parse_env(core.APP_ENV)
    if app.get("IDENTIDAD_API_URL") or app.get("INTEGRACION_MODO", "STUB").upper() != "STUB":
        log("✗ el smoke inicia sesión con las cuentas *_test: necesita INTEGRACION_MODO=STUB y "
            "IDENTIDAD_API_URL / AUTH_JWKS_URL vacíos en deploy/env/.env")
        return False
    if importlib.util.find_spec("PIL") is None:
        log("✗ el smoke genera una foto de prueba con Pillow: `pip install Pillow`")
        return False
    env = {"BASE": base}
    tmp = None
    if not shutil.which("python"):           # el script invoca `python`
        tmp = tempfile.mkdtemp(prefix="tpi-smoke-")
        os.symlink(sys.executable, Path(tmp) / "python")
        env["PATH"] = tmp + os.pathsep + os.environ.get("PATH", "")
    try:
        ok = core.run([bash, "tests/e2e/smoke_e2e.sh"], cwd=ROOT, env_extra=env, log=log,
                      timeout=900) == 0
        if not ok:
            log("  nota: dos smokes en el mismo minuto chocan con RATE_LOGIN_POR_MIN "
                "(ERR_NO_AUTENTICADO en cadena): espera 60 s y repite")
        return ok
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)


# Registro de pasos ejecutables por `ops test`/`ops <paso>`.
PASOS = {"build": build, "vitest": vitest, "contraste": contraste, "api": api, "unit": unit,
         "smoke": smoke, "ui": ui}
CADENA = ["build", "vitest", "contraste", "api", "unit", "smoke"]


def todo(log=print, pasos=None, local=False, con_ui=False):
    """Corre la cadena completa y resume. No se detiene en el primer fallo."""
    pasos = list(pasos or CADENA) + (["ui"] if con_ui and "ui" not in (pasos or CADENA) else [])
    resultados = {}
    for p in pasos:
        log(f"━━ {p} ━━")
        fn = PASOS[p]
        resultados[p] = fn(log=log, local=local) if p in ("api", "unit") else fn(log=log)
    log("━━ resumen ━━")
    for p, ok in resultados.items():
        log(f"  {'✓' if ok else '✗'} {p}")
    return all(resultados.values())
