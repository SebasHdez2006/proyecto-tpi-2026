"""Utilidades compartidas: rutas, parser de .env, subprocess y compose.

Núcleo de scripts/opslib — lo usan ops.py, launcher y el CI. Solo stdlib.
"""
import json
import os
import re
import shutil
import ssl
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEPLOY = ROOT / "deploy"
ENV_FILE = DEPLOY / ".env"                 # interpolación de compose (${VAR})
APP_ENV = DEPLOY / "env" / ".env"          # env_file de los contenedores
STATE_FILE = DEPLOY / ".ops.json"          # último conjunto de overrides usado
SECRETS_DB = ROOT / "database" / "secrets"
SVC_CREDS = SECRETS_DB / "service_credentials.local.txt"

# Overrides de compose por modo de despliegue.
COMPOSE_FILES = {
    "intranet": "docker-compose.intranet.yml",
    "internet": "docker-compose.internet.yml",
    "dev": "docker-compose.dev.yml",
    "mock": "docker-compose.mock.yml",
}
APPS = ["app1", "app2", "app3"]
# Claves cuyo valor se enmascara en los logs (nunca se imprimen en claro).
SECRET_KEYS = re.compile(r"SECRET|PASSWORD|TOKEN|HMAC|KEY|DATABASE_URL", re.I)
PLACEHOLDER = re.compile(r"<[^>]*>|changeme|cambiar", re.I)


# ------------------------------------------------------------------- .env

def _valor(crudo):
    """Valor de una línea KEY=valor como lo interpreta docker compose:
    sin comentario en línea (` #…`) y sin comillas envolventes."""
    v = crudo.strip()
    if v[:1] in ("'", '"'):
        fin = v.find(v[0], 1)
        return v[1:fin] if fin > 0 else v[1:]
    if v.startswith("#"):
        return ""
    return re.split(r"\s+#", v, maxsplit=1)[0].strip()


def parse_env(path):
    """dict con las variables de un archivo .env ({} si no existe)."""
    out = {}
    try:
        lineas = Path(path).read_text(encoding="utf-8").splitlines()
    except OSError:
        return out
    for linea in lineas:
        m = re.match(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$", linea)
        if m:
            out[m.group(1)] = _valor(m.group(2))
    return out


def env_get(path, key, default=""):
    """Lee una variable de un .env (o default si falta)."""
    return parse_env(path).get(key, default)


def enmascarar(clave, valor):
    """'***' para claves sensibles; repr() del valor para el resto."""
    return "***" if SECRET_KEYS.search(clave) else repr(valor)


def env_set(path, updates):
    """Actualiza/añade KEY=valor preservando comentarios. Devuelve la lista
    de cambios (con secretos enmascarados). Deja copia `.bak` si cambia algo."""
    path = Path(path)
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        lines = []
    actuales = parse_env(path)
    out, seen, changed = [], set(), []
    for line in lines:
        m = re.match(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=", line)
        if m and m.group(1) in updates:
            k = m.group(1)
            new = str(updates[k])
            if k in seen:
                continue                     # clave duplicada: queda la primera
            seen.add(k)
            if actuales.get(k, "") != new:
                changed.append(f"{k}: {enmascarar(k, actuales.get(k, ''))} -> {enmascarar(k, new)}")
                out.append(f"{k}={new}")
            else:
                out.append(line)
        else:
            out.append(line)
    for k, v in updates.items():
        if k not in seen:
            out.append(f"{k}={v}")
            changed.append(f"{k}: (nuevo) -> {enmascarar(k, v)}")
    if changed:
        if path.exists():
            shutil.copy2(path, path.with_suffix(path.suffix + ".bak"))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(out) + "\n", encoding="utf-8")
    return changed


# -------------------------------------------------------------- subprocess

def sin_ventana():
    """Kwargs extra para subprocess que ocultan la consola del hijo en Windows.

    El launcher y la tarea programada TPI115-Arranque corren con pythonw
    (sin consola): sin esto, cada hijo de consola (docker, vpncmd, openssl,
    mkcert, pg_dump…) abre una ventana CMD visible — el parpadeo constante
    que produce el watchdog al sondear `docker info` cada 60 s.
    STARTF_USESHOWWINDOW + SW_HIDE crea la consola oculta y los procesos
    nieto que la heredan tampoco parpadean. Fuera de Windows devuelve {}.
    """
    if os.name != "nt":
        return {}
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = 0  # SW_HIDE
    return {"startupinfo": si}


def run(args, cwd=None, env_extra=None, timeout=600, log=print, quiet=False):
    """Lanza un comando volcando su salida a `log`. Devuelve el exit code."""
    args = [str(a) for a in args]
    if not quiet:
        log("$ " + " ".join(args))
    env = dict(os.environ, **(env_extra or {}))
    try:
        p = subprocess.Popen(args, cwd=cwd, env=env, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True,
                             encoding="utf-8", errors="replace",
                             **sin_ventana())
    except FileNotFoundError:
        log(f"✗ no se encontró el ejecutable: {args[0]}")
        return 127
    deadline = time.time() + timeout
    try:
        for line in p.stdout:
            log("  " + line.rstrip())
            if time.time() > deadline:
                p.kill()
                log("✗ timeout")
                return 124
        p.wait(timeout=30)
    except Exception as e:  # noqa: BLE001
        p.kill()
        log(f"✗ {e}")
        return 1
    return p.returncode


def capture(args, cwd=None, timeout=60, input_bytes=None, env_extra=None):
    """Ejecuta y devuelve (exit code, stdout bytes, stderr texto)."""
    try:
        r = subprocess.run([str(a) for a in args], cwd=cwd, capture_output=True,
                           timeout=timeout, input=input_bytes,
                           env=dict(os.environ, **(env_extra or {})),
                           **sin_ventana())
        return r.returncode, r.stdout, r.stderr.decode("utf-8", "replace")
    except FileNotFoundError:
        return 127, b"", f"no se encontró el ejecutable: {args[0]}"
    except subprocess.TimeoutExpired:
        return 124, b"", "timeout"


def docker_ok():
    """True si el daemon de Docker responde (docker info)."""
    return capture(["docker", "info"], timeout=30)[0] == 0


# ----------------------------------------------------------------- compose

def load_state():
    """Último conjunto de overrides usado (deploy/.ops.json) o {}."""
    try:
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_state(**kw):
    """Persiste overrides en .ops.json (merge con lo existente)."""
    st = load_state()
    st.update(kw)
    try:
        STATE_FILE.write_text(json.dumps(st, indent=2), encoding="utf-8")
    except OSError:
        pass
    return st


def compose(modo=None, idp=None, dev=None, mock=None):
    """Prefijo `docker compose -f …` (ejecutar con cwd=DEPLOY).

    Los argumentos en None se toman del último `up` (deploy/.ops.json), para
    que `ps`, `logs`, `restart` o el watchdog usen los mismos overrides."""
    st = load_state()
    modo = st.get("modo", "base") if modo is None else modo
    idp = st.get("idp", False) if idp is None else idp
    dev = st.get("dev", False) if dev is None else dev
    mock = st.get("mock", False) if mock is None else mock
    args = ["docker", "compose", "-f", "docker-compose.yml"]
    if modo in ("intranet", "internet"):
        args += ["-f", COMPOSE_FILES[modo]]
    if dev:
        args += ["-f", COMPOSE_FILES["dev"]]
    if mock:
        args += ["-f", COMPOSE_FILES["mock"]]
    if idp and modo == "intranet":
        args += ["--profile", "idp"]
    return args


# -------------------------------------------------------------------- HTTP

def http_get(url, timeout=8, headers=None, method="GET", data=None):
    """(status, cuerpo bytes, cabeceras). status 0 = sin respuesta (el cuerpo
    lleva el motivo). Nunca verifica TLS: los certs del proyecto son de CA
    interna (mkcert) o autofirmados."""
    req = urllib.request.Request(url, method=method, data=data, headers=headers or {})
    ctx = ssl._create_unverified_context() if url.startswith("https") else None
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
            return r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), dict(e.headers)
    except Exception as e:  # noqa: BLE001
        return 0, str(e).encode(), {}


def http_json(url, **kw):
    """http_get + parse JSON; body None si no es JSON válido."""
    st, body, hdr = http_get(url, **kw)
    try:
        return st, json.loads(body.decode("utf-8")), hdr
    except (ValueError, UnicodeDecodeError):
        return st, None, hdr


def http_ok(url, timeout=8, retries=1, delay=5):
    """GET esperando 2xx/3xx, con reintentos (los contenedores tardan
    ~30-60 s en responder tras un recreate)."""
    for i in range(retries):
        st, _, _ = http_get(url, timeout=timeout)
        if 200 <= st < 400:
            return True
        if i < retries - 1:
            time.sleep(delay)
    return False


def base_url():
    """URL local del stack a través de nginx (HTTPS_PORT del .env)."""
    return f"https://localhost:{env_get(ENV_FILE, 'HTTPS_PORT', '443')}"


def git_commit():
    """SHA corto del HEAD (para trazabilidad en respaldos/logs) o ''."""
    rc, out, _ = capture(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, timeout=10)
    return out.decode().strip() if rc == 0 else ""
