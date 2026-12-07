"""Suites ST-01..ST-10 a nivel API (tests/st/): pytest + httpx contra el
stack real, con restauración del estado semilla por dataset.

`ops st` prepara el entorno y corre las suites en un contenedor efímero de
la imagen app1 (misma red Docker: llega a app1:8000, postgres:5432 y
redis:6379 sin publicar puertos). La restauración por test es:

- DROP/CREATE DATABASE … TEMPLATE tpi115_seed (copia física del seed);
- FLUSHDB de Redis (sesiones, revocaciones, rate-limit);
- stubs_map.json vuelve al contenido del seed.

La plantilla se crea una vez tras `ops seed` (o con `ops st --si`, que
re-siembra primero). OJO: el seed es DESTRUCTIVO (TRUNCATE).
"""
import glob
import os
import re
import sys
from pathlib import Path
from urllib.parse import quote

from . import core, pruebas, stack
from .core import APP_ENV, DEPLOY, ROOT

PYTEST = pruebas.PYTEST
ST_DIR = ROOT / "tests" / "st"
STUBS_DIR = ROOT / "database" / "stubs"
# Override que deja el IdP en modo STUB para las apps (docker-compose.st.yml):
# las suites necesitan POST /sesion con códigos "sub|..." — con Keycloak real
# (perfil idp del modo intranet) el canje OIDC no es ejercitable desde tests.
ST_OVERRIDE = "docker-compose.st.yml"


def _compose():
    """compose() del stack activo + el override ST (IdP STUB en las apps)."""
    return core.compose() + ["-f", ST_OVERRIDE]


def _dsn(db: str) -> str:
    """DSN plano (psycopg3) del usuario migrador contra el host `postgres`."""
    user, pwd, _ = stack._pg()
    return f"postgresql://{user}:{quote(pwd or '', safe='')}@postgres:5432/{db}"


def _plantilla() -> str:
    """Nombre de la base plantilla (POSTGRES_DB + '_seed')."""
    return f"{stack._pg()[2]}_seed"


def _db_app() -> str:
    return stack._pg()[2]


def _crear_plantilla(log):
    """Crea la base plantilla como TEMPLATE de la BD sembrada.

    CREATE DATABASE … TEMPLATE exige que NADIE esté conectado al origen:
    se cortan las conexiones del pool de las apps primero. La plantilla no
    admite conexiones propias — los tests solo la usan de molde.
    """
    db, tpl = _db_app(), _plantilla()
    # Cada sentencia va en su propio -c: DROP/CREATE DATABASE no pueden
    # correr dentro del transaction block implícito de un -c multi-sentencia.
    base = _compose() + ["exec", "-T", "postgres", "psql", "-U", stack._pg()[0],
                         "-d", "postgres", "-v", "ON_ERROR_STOP=1"]
    stmts = [
        "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
        f"WHERE datname='{db}' AND pid<>pg_backend_pid()",
        f"DROP DATABASE IF EXISTS {tpl}",
        f"CREATE DATABASE {tpl} TEMPLATE {db}",
    ]
    for s in stmts:
        rc, out, err = core.capture(base + ["-c", s], cwd=DEPLOY, timeout=300)
        if rc != 0:
            log(f"✗ no se pudo crear la plantilla {tpl}: {err.strip()[:300]}")
            return False
    log(f"✓ plantilla {tpl} lista (TEMPLATE de {db} sembrada)")
    return True


def _plantilla_existe() -> bool:
    rc, out, _ = core.capture(
        _compose() + ["exec", "-T", "postgres", "psql", "-U", stack._pg()[0],
                          "-d", "postgres", "-tAc",
                          f"SELECT 1 FROM pg_database WHERE datname='{_plantilla()}'"],
        cwd=DEPLOY, timeout=60)
    return rc == 0 and b"1" in out


def preparar(log=print, reseed=False):
    """Deja el stack listo para `ops st`: contenedores arriba, migrado,
    sembrado (si hace falta) y plantilla creada."""
    if not core.docker_ok():
        log("✗ Docker no responde — enciende Docker Desktop")
        return False
    if not stack.servicios_arriba():
        log("✗ el stack no está arriba — ejecuta primero: ops up")
        return False
    # IdP STUB: recrea app1/2/3 con docker-compose.st.yml (IDENTIDAD_API_URL="").
    # Compose solo recrea los que cambiaron; nginx/redis/postgres no se tocan.
    log("· aplicando override ST (IdP STUB) en app1/2/3 …")
    if core.run(_compose() + ["up", "-d"], cwd=DEPLOY, timeout=600, log=log) != 0:
        log("✗ no se pudo aplicar docker-compose.st.yml")
        return False
    if not stack.health(log=log, retries=18, delay=5):
        return False
    if not stack.migrate(log=log):
        return False
    if reseed or not _plantilla_existe():
        if not stack.seed(log=log):
            return False
        # El seed reinicia las apps; hay que esperar a que /health responda.
        if not stack.health(log=log, retries=12, delay=5):
            return False
        if not _crear_plantilla(log):
            return False
    else:
        log(f"✓ plantilla {_plantilla()} ya existe (usa --si para re-sembrar)")
    return True


def _pytest_st(rutas, env, log):
    """pytest en contenedor efímero con dos montajes extra respecto a
    pruebas._pytest_contenedor:

    - /repo:ro             → tests/st + secrets (solo lectura)
    - /stubs_rw            → database/stubs/ en LECTURA+ESCRITURA: es el
      MISMO archivo del host que la app monta en /database/stubs_map.json
      (bind mount :ro allí no impide que otro proceso escriba el inode).
      Así los tests cambian escenarios STUB en caliente y la app los
      recarga por mtime sin reiniciar.
    """
    args = _compose() + ["run", "--rm", "--no-deps", "-T",
                             "-v", f"{ROOT}:/repo:ro",
                             "-v", f"{STUBS_DIR}:/stubs_rw",
                             "-w", "/repo"]
    for k, v in env.items():
        args += ["-e", f"{k}={v}"]
    cmd = (f"pip install -q --disable-pip-version-check --root-user-action=ignore {PYTEST} && "
           f"python -m pytest -p no:cacheprovider -q {' '.join(rutas)}")
    return core.run(args + ["app1", "sh", "-c", cmd], cwd=DEPLOY,
                    log=stack._sin_claves(log), timeout=3600) == 0


def _suite_a_archivos(suite):
    """'ST-06' → ['tests/st/test_st06_carnes.py']; None/'all' → todo tests/st."""
    if not suite or suite.lower() in ("all", "todas"):
        return ["tests/st"]
    patron = re.sub(r"[^0-9]", "", suite)
    if not patron:
        raise SystemExit(f"suite inválida: {suite} (formato ST-06)")
    archivos = sorted(glob.glob(str(ST_DIR / f"test_st{patron}_*.py")))
    if not archivos:
        raise SystemExit(f"no hay suite {suite}: no existe tests/st/test_st{patron}_*.py")
    return [str(Path(a).relative_to(ROOT)).replace("\\", "/") for a in archivos]


def run(log=print, suite=None, reseed=False):
    """Prepara el entorno y ejecuta las suites ST (una o todas)."""
    try:
        rutas = _suite_a_archivos(suite)
    except SystemExit as e:
        log(f"✗ {e}")
        return False
    if not preparar(log=log, reseed=reseed):
        return False
    app = core.parse_env(APP_ENV)
    env = {
        "ST_BASE_URL": "http://app1:8000/api/v1",
        "ST_PG_ADMIN_DSN": _dsn("postgres"),
        "ST_PG_DSN": _dsn(_db_app()),
        "ST_REDIS_URL": "redis://redis:6379/0",
        "ST_STUBS_PATH": "/stubs_rw/stubs_map.json",
        "ST_SVC_FILE": "/repo/database/secrets/service_credentials.local.txt",
        "ST_TEMPLATE_DB": _plantilla(),
        "ST_APP_DB": _db_app(),
        "ST_AUTH_SECRET": app.get("AUTH_CLIENT_SECRET", "") or "dev-secret",
        "ST_AUTH_AUDIENCE": app.get("AUTH_AUDIENCE", "account"),
    }
    log(f"━━ suites ST {' '.join(rutas)} ━━")
    ok = _pytest_st(rutas, env, log)
    if not ok:
        log("  nota: cada test restaura la semilla (~1-2 s c/u); si el fallo es "
            "masivo de conexión, verifica `ops ps` y `ops health`")
    return ok
