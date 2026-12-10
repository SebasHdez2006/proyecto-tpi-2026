"""Monitor TPI115: panel CRUD/consumo fuera de la app (monitor/).

Se ejecuta como contenedor efímero en la red ``backend`` del stack, usando
la imagen del backend (ya trae fastapi/psycopg/redis/uvicorn, justo lo que
monitor/requirements.txt necesita) y montando la raíz del repo en /repo —
así ``MONITOR_DATABASE_URL`` apunta a ``postgres`` con el usuario migrador
y ``MONITOR_TOKENS_PATH`` escribe en el tests/load/ real del host.

No hacen falta puertos publicados ni dependencias Python en el host: el
monitor queda en http://localhost:8090 (publicado solo en 127.0.0.1).
"""
import time
import webbrowser
from pathlib import Path

from . import core
from . import stack

CONTENEDOR = "tpi115-monitor"
PUERTO = 8090


def _imagen_app(log=print):
    """Obtiene la referencia local de imagen del servicio app1."""
    rc, out, _ = core.capture(
        core.compose() + ["ps", "-q", "app1"],
        cwd=core.DEPLOY, timeout=30
    )
    cid = out.decode().strip()

    if rc != 0 or not cid:
        return ""

    rc, out, _ = core.capture(
        ["docker", "inspect", "-f", "{{.Config.Image}}", cid],
        timeout=30
    )
    imagen = out.decode().strip()

    if rc != 0 or not imagen:
        return ""

    rc, _, _ = core.capture(
        ["docker", "image", "inspect", imagen],
        timeout=30
    )

    return imagen if rc == 0 else ""

def _red_backend():
    """Red docker donde viven postgres/redis/keycloak (deploy_backend)."""
    rc, out, _ = core.capture(core.compose() + ["ps", "-q", "postgres"],
                              cwd=core.DEPLOY, timeout=30)
    cid = out.decode().strip()
    if rc == 0 and cid:
        rc2, nets, _ = core.capture(
            ["docker", "inspect", "-f",
             "{{range $k,$v := .NetworkSettings.Networks}}{{$k}} {{end}}", cid],
            timeout=30)
        for n in nets.decode().split():
            if n.endswith("_backend") or n == "backend":
                return n
    # Respaldo: el proyecto compose toma el nombre de deploy/.
    return f"{core.DEPLOY.name}_backend"


def monitor(log=print, abrir=True):
    """Lanza el panel monitor/ en segundo plano y abre el navegador.

    Devuelve True si el contenedor arrancó y /api/health responde. Si ya
    hay un contenedor `tpi115-monitor` corriendo lo recrea (la imagen o el
    código pueden haber cambiado). Para detenerlo: `docker stop
    tpi115-monitor`.
    """
    if not core.docker_ok():
        log("✗ Docker no responde — abre Docker Desktop y espera 'Engine running'")
        return False
    imagen = _imagen_app(log)
    if not imagen:
        log("✗ no hay imagen de app1 — levanta el stack primero (`ops up`)")
        return False

    # Credenciales del IdP local para el sync OIDC del monitor (Keycloak
    # vive en la red backend como servicio `keycloak:8080`).
    kc_user = core.env_get(core.ENV_FILE, "KC_ADMIN", "admin")
    kc_pass = core.env_get(core.ENV_FILE, "KC_ADMIN_PASSWORD", "admin")

    # Recrear si ya existe uno con ese nombre (versión vieja del código).
    core.capture(["docker", "rm", "-f", CONTENEDOR], timeout=30)
    args = [
        "docker", "run", "-d", "--rm", "--name", CONTENEDOR,
        "--network", _red_backend(),
        "-e", f"MONITOR_DATABASE_URL={stack.migrador_url(driver='postgresql')}",
        "-e", "REDIS_URL=redis://redis:6379/0",
        "-e", f"KC_ADMIN_URL=http://keycloak:8080",
        "-e", f"KC_ADMIN_USER={kc_user}",
        "-e", f"KC_ADMIN_PASSWORD={kc_pass}",
        "-e", "MONITOR_PORT=8090",
        "-v", f"{core.ROOT}:/repo",
        "-p", f"127.0.0.1:{PUERTO}:{PUERTO}",
        imagen, "python", "/repo/monitor/app.py",
    ]
    rc, out, err = core.capture(args, cwd=core.ROOT, timeout=60)
    cid = out.decode().strip()
    if rc != 0 or not cid:
        detalle = err or out.decode("utf-8", "replace")
        log(f"✗ no se pudo lanzar el monitor: {detalle.strip()[:300]}")
        return False
    log(f"✓ monitor arrancando → http://localhost:{PUERTO}  (docker stop {CONTENEDOR} para detenerlo)")

    # Sondeo breve de /api/health: el panel tarda ~1-2 s en levantar uvicorn.
    url = f"http://localhost:{PUERTO}/api/health"
    for _ in range(10):
        st, body, _ = core.http_get(url, timeout=3)
        if st == 200:
            try:
                import json
                h = json.loads(body.decode())
                log(f"  health: BD {h.get('database')} · Redis {h.get('redis')}")
            except Exception:
                pass
            break
        time.sleep(1)
    else:
        log("⚠ el contenedor arrancó pero /api/health no respondió — "
            f"revisa `docker logs {CONTENEDOR}`")

    if abrir:
        try:
            webbrowser.open(url.rsplit("/api/health", 1)[0])
        except Exception:
            pass
    return True
