"""Ciclo de vida del stack: init, up/down, estado, migraciones y seed."""
import os
import re
import secrets
import shutil
import time
from urllib.parse import quote, urlsplit

from . import core
from .core import APP_ENV, APPS, DEPLOY, ENV_FILE, ROOT


def _pg():
    """(usuario migrador, clave, base) según deploy/env/.env."""
    env = core.parse_env(APP_ENV)
    return (env.get("POSTGRES_USER", "tpi115"), env.get("POSTGRES_PASSWORD", ""),
            env.get("POSTGRES_DB", "tpi115"))


def migrador_url(host="postgres", port=5432, driver="postgresql+psycopg"):
    """DATABASE_URL del usuario MIGRADOR (dueño del esquema; app_user solo
    tiene DML). Se usa para alembic y para el seed."""
    user, pwd, db = _pg()
    return f"{driver}://{user}:{quote(pwd, safe='')}@{host}:{port}/{db}"


def app_user_url(host="postgres", port=5432):
    """DATABASE_URL del usuario de la app, reescrita al host dado (para los
    tests que corren en otro contenedor de la misma red)."""
    u = urlsplit(core.env_get(APP_ENV, "DATABASE_URL").replace("postgresql+psycopg", "postgresql"))
    return f"postgresql://{u.username}:{u.password or ''}@{host}:{port}{u.path}"


# -------------------------------------------------------------------- init

def init(plantilla="intranet", log=print):
    """Crea deploy/.env y deploy/env/.env desde las plantillas, generando los
    secretos locales que estén vacíos. Nunca pisa un archivo existente."""
    creado = False
    if not ENV_FILE.exists():
        shutil.copy2(DEPLOY / ".env.example", ENV_FILE)
        core.env_set(ENV_FILE, {"KC_ADMIN_PASSWORD": secrets.token_urlsafe(16)})
        os.chmod(ENV_FILE, 0o600)
        log(f"+ {ENV_FILE.relative_to(ROOT)} (desde .env.example)")
        creado = True
    else:
        log(f"= {ENV_FILE.relative_to(ROOT)} ya existe — no se toca")
    if not APP_ENV.exists():
        origen = DEPLOY / "env" / f".env.{plantilla}"
        if not origen.exists():
            origen = DEPLOY / "env" / ".env.example"
        shutil.copy2(origen, APP_ENV)
        env = core.parse_env(APP_ENV)
        nuevos = {}
        for k in ("POSTGRES_PASSWORD", "CARNE_QR_HMAC_SECRET", "SERVICE_API_KEY",
                  "AUTH_CLIENT_SECRET"):
            if not env.get(k) or core.PLACEHOLDER.search(env[k]):
                nuevos[k] = secrets.token_urlsafe(24)
        url = env.get("DATABASE_URL", "")
        if not url or core.PLACEHOLDER.search(url):
            db = env.get("POSTGRES_DB", "tpi115")
            nuevos["DATABASE_URL"] = (f"postgresql+psycopg://app_user:"
                                      f"{secrets.token_urlsafe(18)}@postgres:5432/{db}")
        core.env_set(APP_ENV, nuevos)
        os.chmod(APP_ENV, 0o600)
        (APP_ENV.with_suffix(".bak")).unlink(missing_ok=True)
        log(f"+ {APP_ENV.relative_to(ROOT)} (desde {origen.name}; "
            f"secretos generados: {', '.join(nuevos) or 'ninguno'})")
        creado = True
    else:
        log(f"= {APP_ENV.relative_to(ROOT)} ya existe — no se toca")
    return creado


# ------------------------------------------------------------ ciclo de vida

def up(modo=None, idp=None, dev=None, mock=None, build=False, log=print, timeout=1200):
    """Levanta el stack. Los overrides no indicados se heredan del último
    `up` (deploy/.ops.json), así `up --dev` no pierde el modo intranet."""
    if not docker_listo(log):
        return False
    st = core.load_state()
    sel = {"modo": modo if modo is not None else st.get("modo", "base"),
           "idp": idp if idp is not None else st.get("idp", False),
           "dev": dev if dev is not None else st.get("dev", False),
           "mock": mock if mock is not None else st.get("mock", False)}
    args = core.compose(**sel) + ["up", "-d", "--remove-orphans"]
    if build:
        args.append("--build")
    if core.run(args, cwd=DEPLOY, timeout=timeout, log=log) != 0:
        log("✗ docker compose up falló — ver salida arriba")
        return False
    core.save_state(**sel, detenido=False)
    return True


def down(log=print):
    """Detiene el stack. Nunca usa -v: los volúmenes (la BD) se conservan."""
    ok = core.run(core.compose() + ["down", "--remove-orphans"], cwd=DEPLOY, log=log) == 0
    if ok:
        core.save_state(detenido=True)    # el watchdog no revierte un apagado planificado
    return ok


def restart(servicios=None, log=print):
    """Reinicia servicios (por defecto las tres réplicas app1-3)."""
    return core.run(core.compose() + ["restart"] + list(servicios or APPS),
                    cwd=DEPLOY, log=log) == 0


def ps(log=print):
    """Estado de los contenedores del proyecto compose."""
    return core.run(core.compose() + ["ps"], cwd=DEPLOY, log=log) == 0


def logs(servicio=None, tail=100, follow=False, log=print):
    """Últimas líneas de log; con follow queda abierto hasta Ctrl+C."""
    args = core.compose() + ["logs", f"--tail={tail}"]
    if follow:
        args.append("-f")
    if servicio:
        args.append(servicio)
    return core.run(args, cwd=DEPLOY, log=log, timeout=86400 if follow else 120) == 0


def docker_listo(log=print):
    """True si Docker responde; si no, avisa de abrir Docker Desktop."""
    if core.docker_ok():
        return True
    log("✗ Docker no responde — abre Docker Desktop y espera 'Engine running'")
    return False


def servicios_arriba():
    """{servicio: estado} de los contenedores del proyecto compose."""
    rc, out, _ = core.capture(core.compose() + ["ps", "-a", "--format",
                              "{{.Service}}\t{{.State}}\t{{.Health}}"], cwd=DEPLOY)
    estado = {}
    if rc == 0:
        for linea in out.decode("utf-8", "replace").splitlines():
            p = linea.split("\t")
            if len(p) >= 2:
                estado[p[0]] = p[1] + (f" ({p[2]})" if len(p) > 2 and p[2] else "")
    return estado


def health(log=print, url=None, retries=1, delay=5):
    """Chequeo de salud: Docker, contenedores, /health por nginx y rotación
    de nodos. Devuelve True solo si todo lo crítico responde."""
    ok = True
    if not docker_listo(log):
        return False
    estado = servicios_arriba()
    for svc in ["nginx", *APPS, "postgres", "redis"]:
        st = estado.get(svc, "ausente")
        bien = st.startswith("running")
        ok &= bien
        log(f"  {'✓' if bien else '✗'} {svc:<9} {st}")
    for svc, st in estado.items():
        if svc not in ("nginx", *APPS, "postgres", "redis"):
            log(f"  {'✓' if st.startswith('running') else '⚠'} {svc:<9} {st}")
    base = (url or core.base_url()).rstrip("/")
    vivo = core.http_ok(f"{base}/api/v1/health", retries=retries, delay=delay)
    ok &= vivo
    log(f"  {'✓' if vivo else '✗'} GET {base}/api/v1/health")
    if vivo:
        # Rotación round-robin de nginx: varias llamadas a /info deben
        # devolver los 3 node_id distintos (RN-xx de alta disponibilidad).
        nodos = set()
        for _ in range(9):
            _, data, _ = core.http_json(f"{base}/api/v1/info", timeout=5)
            if isinstance(data, dict) and data.get("node_id"):
                nodos.add(data["node_id"])
        bien = len(nodos) >= 3
        log(f"  {'✓' if bien else '⚠'} balanceo: responden {len(nodos)}/3 nodos "
            f"({', '.join(sorted(nodos)) or '—'})")
    return ok


# ----------------------------------------------------- esquema y datos

def _psql(sql, log=print):
    """Ejecuta SQL en el contenedor postgres; devuelve (rc, salida)."""
    user, _, db = _pg()
    rc, out, err = core.capture(core.compose() + ["exec", "-T", "postgres", "psql", "-U", user,
                                "-d", db, "-v", "ON_ERROR_STOP=1", "-At", "-c", sql],
                                cwd=DEPLOY, timeout=60)
    if rc != 0:
        log(f"✗ psql: {err.strip()[-300:]}")
    return rc, out.decode("utf-8", "replace").strip()


def bd_nueva():
    """True si la base aún no tiene migraciones aplicadas (instalación nueva):
    hasta `migrate` las apps no pueden conectar y /health no responde."""
    rc, out = _psql("SELECT to_regclass('public.alembic_version') IS NULL", lambda m: None)
    return rc == 0 and out == "t"


def migrate(log=print):
    """Crea el rol `app_user` si falta (con la clave de DATABASE_URL) y aplica
    `alembic upgrade head` como usuario MIGRADOR (app_user no tiene DDL)."""
    u = urlsplit(core.env_get(APP_ENV, "DATABASE_URL").replace("postgresql+psycopg", "postgresql"))
    rol, clave = u.username or "app_user", u.password or ""
    if not re.fullmatch(r"[a-z_][a-z0-9_]*", rol):
        log(f"✗ usuario de DATABASE_URL inválido: {rol!r}")
        return False
    if not clave or core.PLACEHOLDER.search(clave):
        log("✗ DATABASE_URL no tiene la clave de app_user — completa deploy/env/.env "
            "(o ejecuta `ops init` en una instalación nueva)")
        return False
    clave_sql = clave.replace("'", "''")
    rc, out = _psql(f"SELECT 1 FROM pg_roles WHERE rolname='{rol}'", log)
    if rc != 0:
        return False
    if out != "1":
        if _psql(f"CREATE ROLE {rol} LOGIN PASSWORD '{clave_sql}'", log)[0] != 0:
            return False
        log(f"+ rol {rol} creado")
    rc = core.run(core.compose() + ["exec", "-T", "-e", f"DATABASE_URL={migrador_url()}",
                  "app1", "alembic", "upgrade", "head"], cwd=DEPLOY, log=_sin_claves(log))
    if rc != 0:
        log("✗ alembic falló")
        return False
    log("✓ esquema al día (alembic head)")
    return True


def _sin_claves(log):
    """Enmascara credenciales de URLs y variables sensibles en los logs."""
    def seguro(m):
        m = re.sub(
            r"://([^:/@\s]+):[^@\s]+@",
            r"://\1:***@", m
        )
        m = re.sub(
            r"\b([A-Za-z_][A-Za-z0-9_]*)=([^\s]+)",
            lambda x: (
                f"{x.group(1)}=***"
                if core.SECRET_KEYS.search(x.group(1))
                else x.group(0)
            ),
            m
        )
        log(m)

    return seguro


def seed(log=print, entorno="PRUEBAS"):
    """Re-siembra los datos de prueba (DESTRUCTIVO: TRUNCATE). Corre en un
    contenedor efímero de la red del stack: no requiere Python ni puertos
    publicados en el host. Regenera database/secrets y stubs_map.json."""
    app_entorno = core.env_get(APP_ENV, "APP_ENTORNO").upper()
    if app_entorno == "PRODUCCION":
        log("✗ APP_ENTORNO=PRODUCCION — el seed borra datos; se rechaza")
        return False
    for d in ("secrets", "stubs"):
        (ROOT / "database" / d).mkdir(exist_ok=True)
    cmd = ("pip install -q --disable-pip-version-check --root-user-action=ignore "
           "-r /database/seed/requirements-seed.txt && "
           "python /database/seed/seed_data_v2.py")
    if os.name == "posix":   # el contenedor corre como root: devolver los archivos al usuario
        cmd += f" && chown -R {os.getuid()}:{os.getgid()} /database/secrets /database/stubs"
    args = core.compose() + [
        "run", "--rm", "--no-deps", "-T",
        *[a for d in ("seed", "secrets", "stubs")
          for a in ("-v", f"{ROOT / 'database' / d}:/database/{d}")],
        "-e", f"SEED_DATABASE_URL={migrador_url(driver='postgresql')}",
        "-e", f"APP_ENTORNO={entorno}",
        "app1", "sh", "-c", cmd]
    if core.run(args, cwd=DEPLOY, log=_sin_claves(log), timeout=1800) != 0:
        log("✗ seed falló")
        return False
    restart(log=log)
    log("✓ seed aplicado — las credenciales svc_* se regeneraron "
        "(database/secrets/, gitignored)")
    return True


def watchdog(log=print, intervalo=60, una_vez=False, fallos_max=2, parar=None):
    """Vigila /health; tras `fallos_max` fallos seguidos relanza `compose up -d`
    y, si aun así no responde, reinicia las apps. `parar` es un
    threading.Event opcional para detenerlo (GUI)."""
    url = lambda: core.base_url() + "/api/v1/health"   # noqa: E731
    fallos = 0
    while True:
        ok = core.docker_ok() and core.http_ok(url(), timeout=8)
        hora = time.strftime("%Y-%m-%d %H:%M:%S")
        if not ok and core.load_state().get("detenido"):
            if fallos == 0:
                log(f"{hora} = stack detenido con `down` — el watchdog espera a `up`")
            fallos = 1 if not una_vez else fallos
            if una_vez:
                return False
        elif ok:
            if fallos or una_vez:
                log(f"{hora} ✓ stack sano")
            fallos = 0
        else:
            fallos += 1
            log(f"{hora} ✗ /health no responde ({fallos}/{fallos_max})")
            if fallos >= fallos_max or una_vez:
                log("→ recuperación: docker compose up -d")
                up(log=log)
                ok = core.http_ok(url(), retries=12, delay=5)
                if not ok:
                    restart(log=log)
                    ok = core.http_ok(url(), retries=12, delay=5)
                log("✓ recuperado" if ok else "✗ sigue caído — revisar los logs")
                fallos = 0
        if una_vez:
            return ok
        if parar is not None:
            if parar.wait(intervalo):
                return True
        else:
            time.sleep(intervalo)
