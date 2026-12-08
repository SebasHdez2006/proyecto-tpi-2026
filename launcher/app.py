#!/usr/bin/env python3
"""TPI115 — Arrancador del servidor (modos INTRANET e INTERNET).

GUI tkinter sin dependencias externas (solo stdlib de Python). Automatiza
lo que cambia en cada encendido del PC o despliegue (procedimiento 17 del
manual): conecta la VPN, detecta la IP 10.77.2.x, escribe los .env con los
parámetros del modo, levanta el stack docker-compose correspondiente y
verifica que /health responda.

  INTRANET : VPN SoftEther + Keycloak local (--profile idp) + override
             docker-compose.intranet.yml. Pensado para el laboratorio UES.
  INTERNET : dominio público + IdP institucional reales + override
             docker-compose.internet.yml (sin VPN ni Keycloak local).

Las pestañas «Operación» e «Integración» exponen el núcleo compartido con
el CLI (scripts/opslib, `python scripts/ops.py`): estado, respaldo y
restauración, pruebas, readiness para INTEGRACION_MODO=REAL y conformidad
de contrato con los sistemas de otros grupos. Así la GUI y el CLI nunca se
desincronizan: ambos llaman a las mismas funciones.

Los campos se guardan en launcher/config.json (gitignored — contiene la
cuenta VPN y el client_secret, nunca se commitea).

Uso:
  python launcher/app.py               GUI interactiva
  python launcher/app.py --auto        sin ventana: arranca con la config
                                       guardada y sale (tarea programada
                                       de Windows al iniciar sesión)
  python launcher/app.py --auto --watchdog   …y se queda vigilando /health
"""

import json
import os
import queue
import re
import shutil
import socket
import ssl
import subprocess
import sys
import threading
import time
import tkinter as tk
import urllib.parse
import urllib.request
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk

# opslib es el núcleo operativo compartido con `python scripts/ops.py`
# (estado, stack, respaldo, pruebas, readiness, integración). Se añade
# scripts/ al sys.path para importarlo como paquete aunque el launcher viva
# fuera de esa carpeta.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from opslib import backup as ops_backup          # noqa: E402
from opslib import core as ops_core              # noqa: E402
from opslib import integracion as ops_integracion  # noqa: E402
from opslib import monitor as ops_monitor        # noqa: E402
from opslib import pruebas as ops_pruebas        # noqa: E402
from opslib import readiness as ops_readiness    # noqa: E402
from opslib import stack as ops_stack            # noqa: E402

# --- Rutas del proyecto -------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent          # raíz del repo
DEPLOY = ROOT / "deploy"                                # compose + env + certs
# deploy/.env: variables de interpolación de docker compose (${HTTP_PORT},
# ${DOMAIN}, VITE_IDP_* que se hornean en la imagen de nginx del frontend).
ENV_FILE = DEPLOY / ".env"
# deploy/env/.env: env_file de los contenedores app/postgres/etc.
# (AUTH_ISSUER, CORS, INTEGRACION_MODO, POSTGRES_PASSWORD…).
APP_ENV = DEPLOY / "env" / ".env"
# Plantilla del modo internet: el flujo la copia a env/.env cuando cambia
# de modo (deploy/env/.env.internet).
ENV_INTERNET = DEPLOY / "env" / ".env.internet"
# Certificados TLS que sirve nginx (server.crt/server.key, mkcert o real).
CERTS = DEPLOY / "certs"
# Script que crea el realm tpi115 y el client carne-pwa en Keycloak local.
SETUP_SCRIPT = ROOT / "scripts" / "oidc" / "keycloak_setup.py"
# Preferencias del launcher (modos, campos, checkboxes). Gitignored.
CONFIG_FILE = Path(__file__).resolve().parent / "config.json"

# Comando base de docker compose; los overrides por modo se añaden después.
COMPOSE_BASE = ["docker", "compose", "-f", "docker-compose.yml"]
# Overrides por modo: intranet usa docker-compose.intranet.yml; internet usa
# docker-compose.internet.yml (sin VPN ni Keycloak local).
MODE_FILES = {
    "intranet": ["-f", "docker-compose.intranet.yml"],
    "internet": ["-f", "docker-compose.internet.yml"],
}

# Campos por modo: (clave_config, etiqueta, default).
# Se renderizan como filas Entry en la pestaña Arranque. El orden importa:
# es el orden visual del formulario.
FIELDS = {
    "intranet": [
        ("ip_vpn",        "IP VPN del equipo",            "10.77.2.10"),
        ("dominio",       "Dominio (vacío = {ip}.nip.io)", ""),
        ("puerto_http",   "Puerto HTTP",                  "8080"),
        ("puerto_https",  "Puerto HTTPS",                 "9443"),
        ("puerto_kc",     "Puerto Keycloak (admin :8081)","8081"),
        ("cuenta_vpn",    "Cuenta VPN (SoftEther)",       "g2_david_hernandez"),
        ("vpncmd",        "Ruta vpncmd.exe",              r"C:\Program Files\SoftEther VPN Client\vpncmd.exe"),
    ],
    "internet": [
        ("dominio",       "Dominio público",              "registro-g2.campus.dpdns.org"),
        ("idp_url",       "URL base del IdP",             "https://idp.campus.dpdns.org:8443"),
        ("realm",         "Realm OIDC",                   "campus"),
        ("client_id",     "Client ID OIDC",               "registro-g2"),
        ("client_secret", "Client secret OIDC",           ""),
        ("audience",      "Audience (opcional)",          ""),
        ("puerto_http",   "Puerto HTTP",                  "80"),
        ("puerto_https",  "Puerto HTTPS",                 "443"),
    ],
}
# Checkboxes por modo: (clave_config, etiqueta, default).
CHECKS = {
    "intranet": [
        ("conectar_vpn", "Conectar VPN antes de iniciar", True),
        ("oidc_local",   "Levantar Keycloak local (OIDC)", True),
        ("dev_ports",    "Publicar puertos dev (monitor 55432/57379)", False),
        ("auto_ip",      "Detectar IP de ipconfig automáticamente", True),
    ],
    "internet": [
        ("check_dns",    "Verificar DNS público del dominio", True),
        ("check_cert",   "Verificar cert en deploy/certs", True),
    ],
}


# ---------------------------------------------------------------- utilidades
# Las funciones de esta sección son las "piezas" que usan tanto los flujos
# (flow_intranet/flow_internet) como las pestañas Operación/Integración.
# `log`/`set_status` escriben en la cola `q` que la GUI drena en el widget
# de texto; en modo --auto, `auto()` las redefine para imprimir a stdout y
# a auto.log.

def log(msg):
    """Encola una línea de log para la GUI (o auto.log en modo --auto)."""
    q.put(("log", msg))


def set_status(msg):
    """Encola un mensaje para la barra de estado inferior de la GUI."""
    q.put(("status", msg))


def detect_vpn_ips():
    """IPs 10.77.x.x de adaptadores con IPv4 (ignora DNS/gateway .1).

    Parsea `ipconfig` (Windows) buscando líneas "IPv4 Address"/"Dirección
    IPv4" con una IP del rango plano de la VPN UES (10.77.0.0/16, AGENTS.md).
    Descarta la .1 de cada adaptador (gateway/DNS, no la IP del equipo).
    Devuelve la lista deduplicada en orden de aparición.
    """
    try:
        out = subprocess.run(["ipconfig"], capture_output=True, text=True,
                             encoding="utf-8", errors="replace",
                             timeout=15, **ops_core.sin_ventana()).stdout
    except Exception:
        return []
    ips = []
    for line in out.splitlines():
        if "IPv4" not in line:
            continue
        m = re.search(r"\b(10\.77\.\d+\.\d+)\b", line)
        if m:
            ip = m.group(1)
            if ip not in ips and not ip.endswith(".1"):
                ips.append(ip)
    return ips


def env_get(path, key):
    """Lee KEY=value de un .env (primer match). Devuelve '' si no existe.

    No interpreta comillas ni export — los .env del proyecto usan el formato
    plano KEY=valor que espera docker compose.
    """
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            m = re.match(rf"^\s*{re.escape(key)}\s*=\s*(.*)$", line)
            if m:
                return m.group(1).strip()
    except OSError:
        pass
    return ""


# Claves cuyo valor se enmascara como *** en el log de cambios (no filtrar
# secretos a la GUI ni a auto.log).
SECRET_KEYS = re.compile(r"SECRET|PASSWORD|TOKEN|HMAC|KEY", re.I)


def env_set(path, updates):
    """Actualiza/añade KEY=value en un .env preservando comentarios y orden.

    Reglas:
      - Solo toca las claves presentes en `updates`; el resto de líneas
        (comentarios, blanks, otras vars) quedan intactas.
      - Antes de escribir hace backup en <archivo>.bak (shutil.copy2).
      - Devuelve la lista de cambios "KEY: viejo -> nuevo"; los valores de
        claves sensibles (SECRET/PASSWORD/TOKEN/HMAC/KEY) salen como ***.
      - Si no hay cambios reales no escribe nada (evita tocar mtime).
    """
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        lines = []
    out, seen, changed = [], set(), []

    def show(k, v):
        return "***" if SECRET_KEYS.search(k) else repr(v)

    for line in lines:
        m = re.match(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=", line)
        if m and m.group(1) in updates:
            k = m.group(1)
            new = updates[k]
            if env_get(path, k) != new:
                changed.append(f"{k}: {show(k, env_get(path, k))} -> {show(k, new)}")
            out.append(f"{k}={new}")
            seen.add(k)
        else:
            out.append(line)
    # Claves nuevas (no estaban en el archivo) se añaden al final.
    for k, v in updates.items():
        if k not in seen:
            out.append(f"{k}={v}")
            changed.append(f"{k}: (nuevo) -> {show(k, v)}")
    if changed:
        shutil.copy2(path, path.with_suffix(path.suffix + ".bak"))
        path.write_text("\n".join(out) + "\n", encoding="utf-8")
    return changed


def run_cmd(args, cwd=None, env_extra=None, timeout=600):
    """Lanza comando y vuelca su salida al log en tiempo real. Exit code.

    stdout+stderr se fusionan (stderr=STDOUT) para que los errores de
    docker compose aparezcan en orden en el widget de log. Timeout por
    defecto 10 min (los builds de imágenes pueden tardar); devuelve 124 si
    se mata por tiempo, 127 si el ejecutable no existe.
    """
    log(f"$ {' '.join(str(a) for a in args)}")
    env = dict(os.environ, **(env_extra or {}))
    try:
        p = subprocess.Popen([str(a) for a in args], cwd=cwd, env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding="utf-8", errors="replace",
                             **ops_core.sin_ventana())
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
    except Exception as e:
        log(f"✗ {e}")
        return 1
    return p.returncode


def http_ok(url, timeout=8, retries=1, delay=5):
    """GET esperando 2xx/3xx. Reintenta `retries` veces cada `delay`s.

    Los contenedores tardan ~30-60s en levantar tras un `up -d`/recreate,
    así que la verificación final de los flujos usa retries=5-15. HTTPS usa
    contexto sin verificar (los certs son autofirmados/mkcert locales).
    """
    for i in range(retries):
        try:
            ctx = (ssl._create_unverified_context()
                   if url.startswith("https") else None)
            with urllib.request.urlopen(url, timeout=timeout,
                                        context=ctx) as r:
                if 200 <= r.status < 400:
                    return True
        except Exception:
            pass
        if i < retries - 1:
            time.sleep(delay)
    return False


def docker_ok():
    """True si `docker info` responde (Docker Desktop corriendo)."""
    return run_cmd_quiet(["docker", "info"]) == 0


def run_cmd_quiet(args, timeout=30):
    """Como run_cmd pero sin volcar salida — para sondas (docker info)."""
    try:
        return subprocess.run([str(a) for a in args], capture_output=True,
                              timeout=timeout, **ops_core.sin_ventana()).returncode
    except Exception:
        return 1


def vpn_connect(cfg, log):
    """Conecta la cuenta VPN SoftEther vía vpncmd.exe (modo intranet).

    vpncmd /CLIENT /CMD "AccountConnect <cuenta>" es no interactivo. Si el
    ejecutable no existe (VPN no instalada) solo avisa y devuelve False —
    el flujo continúa porque la IP puede estar ya conectada a mano.
    """
    exe = cfg.get("vpncmd") or r"C:\Program Files\SoftEther VPN Client\vpncmd.exe"
    cuenta = cfg.get("cuenta_vpn") or "g2_david_hernandez"
    if not Path(exe).exists():
        log(f"⚠ vpncmd no existe en {exe} — conecta la VPN manualmente")
        return False
    r = subprocess.run([exe, "/CLIENT", "/CMD", f"AccountConnect {cuenta}"],
                       capture_output=True, text=True, timeout=90,
                       encoding="utf-8", errors="replace",
                       **ops_core.sin_ventana())
    out = (r.stdout or "") + (r.stderr or "")
    for line in out.strip().splitlines()[-4:]:
        log(f"  vpncmd: {line.strip()}")
    return r.returncode == 0


def cert_sans():
    """SANs del cert actual vía openssl (o None si no se puede leer).

    Se usa para avisar si el cert no cubre la IP/dominio actual tras un
    cambio de IP VPN — el navegador marcaría error de certificado.
    """
    crt = CERTS / "server.crt"
    if not crt.exists() or not shutil.which("openssl"):
        return None
    try:
        out = subprocess.run(["openssl", "x509", "-in", str(crt), "-noout",
                              "-ext", "subjectAltName"],
                             capture_output=True, text=True,
                             encoding="utf-8", errors="replace",
                             timeout=15, **ops_core.sin_ventana()).stdout
        return out
    except Exception:
        return None


def regen_cert(ip, dominio, log):
    """Regenera el cert mkcert cubriendo IP + nip.io + dominio + localhost.

    mkcert crea un CA local de confianza; el cert resultante evita los
    avisos de "conexión no privada" en el navegador durante las pruebas.
    Hace backup del par crt/key anterior antes de sobrescribir.
    """
    mkcert = shutil.which("mkcert")
    if not mkcert:
        log("✗ mkcert no está en PATH — instala mkcert o genera el cert a mano")
        return False
    names = [ip, f"{ip}.nip.io", "localhost", "127.0.0.1"]
    if dominio and dominio != f"{ip}.nip.io":
        names.append(dominio)
    cert, key = CERTS / "server.crt", CERTS / "server.key"
    for f in (cert, key):
        if f.exists():
            shutil.copy2(f, f.with_suffix(f.suffix + ".bak"))
    log(f"$ mkcert -cert-file server.crt -key-file server.key {' '.join(names)}")
    r = subprocess.run([mkcert, "-cert-file", "server.crt", "-key-file",
                        "server.key"] + names, cwd=CERTS,
                       capture_output=True, text=True, timeout=60,
                       encoding="utf-8", errors="replace",
                       **ops_core.sin_ventana())
    log((r.stdout + r.stderr).strip()[-600:])
    ok = r.returncode == 0 and cert.exists() and key.exists()
    if ok:
        log("✓ cert regenerado — recuerda `docker compose restart nginx` si ya estaba up")
    return ok


# ------------------------------------------------------- Keycloak Admin API
# Helpers para hablar con la Admin REST API de Keycloak sin dependencias
# (urllib). Solo se usan en modo intranet con Keycloak local.

def _kc_req(base, path, method="GET", token=None, data=None):
    """Request autenticado a la Admin API de Keycloak."""
    req = urllib.request.Request(base + path, method=method)
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        req.add_header("Content-Type", "application/json")
    return urllib.request.urlopen(req, data=body, timeout=15)


def _kc_admin():
    """Creds del admin bootstrap de Keycloak: env > deploy/.env > default.

    deploy/.env es gitignored y guarda el KC_ADMIN_PASSWORD real (el compose
    lo usa para el bootstrap; sin él Keycloak queda con admin/admin).
    """
    return (os.environ.get("KC_ADMIN_USER") or env_get(ENV_FILE, "KC_ADMIN") or "admin",
            os.environ.get("KC_ADMIN_PASSWORD") or env_get(ENV_FILE, "KC_ADMIN_PASSWORD") or "admin")


def kc_add_redirect_uris(kc_base, realm, client_id, uris, log):
    """Añade redirect URIs al client del realm vía Admin API (idempotente).

    Flujo OIDC: tras login el IdP redirige a {app}/api/v1/sesion/callback.
    Cada dominio/puerto nuevo necesita su URI registrada o Keycloak rechaza
    el callback con 'Invalid parameter: redirect_uri'. Este helper obtiene
    el token admin (password grant contra master/admin-cli), localiza el
    client por clientId, fusiona las URIs nuevas con las existentes y hace
    PUT del client completo.
    """
    try:
        kc_user, kc_pass = _kc_admin()
        data = urllib.parse.urlencode({
            "client_id": "admin-cli", "grant_type": "password",
            "username": kc_user,
            "password": kc_pass,
        }).encode()
        req = urllib.request.Request(
            f"{kc_base}/realms/master/protocol/openid-connect/token", data=data)
        tok = json.loads(urllib.request.urlopen(req, timeout=15).read())["access_token"]
    except Exception as e:
        log(f"✗ Keycloak admin token: {e}")
        return False
    try:
        clients = json.loads(_kc_req(
            kc_base, f"/admin/realms/{realm}/clients?clientId={client_id}",
            token=tok).read())
        if not clients:
            log(f"✗ client '{client_id}' no existe en realm {realm}")
            return False
        cid = clients[0]["id"]
        client = json.loads(_kc_req(
            kc_base, f"/admin/realms/{realm}/clients/{cid}", token=tok).read())
        actuales = client.get("redirectUris") or []
        nuevas = [u for u in uris if u not in actuales]
        if not nuevas:
            log("✓ redirect URIs ya actualizadas")
            return True
        client["redirectUris"] = actuales + nuevas
        _kc_req(kc_base, f"/admin/realms/{realm}/clients/{cid}",
                method="PUT", token=tok, data=client)
        for u in nuevas:
            log(f"  + redirect URI: {u}")
        log("✓ Keycloak actualizado")
        return True
    except Exception as e:
        log(f"✗ Keycloak update: {e}")
        return False


def update_setup_script(uris, log):
    """Mantiene REDIRECT_URIS de keycloak_setup.py al día (mejor esfuerzo).

    El script de setup es la fuente reproducible del realm; si el launcher
    añade URIs por Admin API, también las refleja aquí para que un
    `keycloak_setup.py` futuro no las pierda. Si el regex no encuentra el
    bloque, no hace nada (no es crítico).
    """
    try:
        text = SETUP_SCRIPT.read_text(encoding="utf-8")
    except OSError:
        return
    m = re.search(r"(REDIRECT_URIS\s*=\s*\[)(.*?)(\n\])", text, re.S)
    if not m:
        return
    body = m.group(2)
    added = []
    for u in uris:
        if f'"{u}"' not in body:
            added.append(f'    "{u}",')
    if not added:
        return
    nuevo = m.group(1) + body.rstrip() + "\n" + "\n".join(added) + m.group(3)
    SETUP_SCRIPT.write_text(text[:m.start()] + nuevo + text[m.end():],
                            encoding="utf-8")
    log(f"  keycloak_setup.py: +{len(added)} redirect URI(s)")


# ------------------------------------------------------------------- flujos
# Los dos flujos comparten la misma estructura: validar config -> Docker ->
# (VPN|DNS) -> escribir .env -> readiness -> compose up -> verificar health.
# Devuelven True si el stack quedó respondiendo.

def flow_intranet(cfg, log):
    """Arranque modo INTRANET (VPN UES + Keycloak local).

    Pasos:
      1) Docker Desktop responde.
      2) Conectar VPN SoftEther (si está habilitado) y detectar la IP real
         10.77.x.x — si difiere de la del campo, se usa la real y se
         actualiza la GUI (q.put 'set_ip').
      3) Aviso si la IP cae en el rango DHCP de clientes (100-253) en vez
         del rango de servidores con IP fija (2-99, PLAN-IP-FIJAS-GRUPO2).
      4) Escribir deploy/.env (puertos, issuer OIDC local, dominio) y
         deploy/env/.env (AUTH_ISSUER, CORS con todos los orígenes).
      5) Readiness de integración REAL (opslib) — aborta si falta config.
      6) docker compose --profile idp up -d (+ --build si cambiaron VITE_*).
      7) Verificar /health por localhost y por IP, Keycloak .well-known y
         que el cert cubra la IP actual.
    """
    ip = (cfg.get("ip_vpn") or "").strip()
    http_p = cfg.get("puerto_http") or "8080"
    https_p = cfg.get("puerto_https") or "9443"
    kc_p = cfg.get("puerto_kc") or "8081"
    dominio = (cfg.get("dominio") or "").strip() or f"{ip}.nip.io"

    log("== MODO INTRANET ==")
    if not re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", ip):
        log("✗ IP VPN inválida — corrígela en el campo 'IP VPN'")
        return False

    # 1) Docker
    log("[1/5] Docker Desktop…")
    if not docker_ok():
        log("✗ Docker no responde — abre Docker Desktop y espera 'Engine running'")
        return False
    log("  ✓ docker ok")

    # 2) VPN
    if cfg.get("conectar_vpn", True):
        log("[2/5] Conectando VPN…")
        vpn_connect(cfg, log)
    else:
        log("[2/5] VPN: omitida por configuración")

    # 3) IP real
    log("[3/5] Detectando IP VPN…")
    ips = detect_vpn_ips()
    if ips:
        real = ips[0]
        log(f"  ipconfig → {', '.join(ips)}")
        if real != ip:
            log(f"  ⚠ la IP real es {real}, no {ip} — se usa la REAL")
            ip = real
            dominio = (cfg.get("dominio") or "").strip() or f"{ip}.nip.io"
            q.put(("set_ip", ip))
    else:
        log("  ⚠ no se detectó IP 10.77.x — ¿VPN conectada? Se usa la del campo")

    # Esquema docente: 2-99 = IPs fijas de servidores, 100-253 = clientes DHCP
    ultimo_octeto = ip.rsplit(".", 1)[-1]
    if ultimo_octeto.isdigit() and int(ultimo_octeto) >= 100:
        log("  ⚠ IP del rango DINÁMICO de clientes (100-253). El docente"
            " recomienda IP fija 2-99 para servidores — ver"
            " docs/vpn/PLAN-IP-FIJAS-GRUPO2.md y scripts/vpn/")

    # 4) .env
    log("[4/5] Actualizando .env…")
    issuer = f"http://{ip}:{kc_p}/realms/tpi115"
    cambios = env_set(ENV_FILE, {
        "HTTP_PORT": http_p,
        "HTTPS_PORT": https_p,
        "VITE_IDP_AUTHORIZE_URL":
            f"{issuer}/protocol/openid-connect/auth",
        "VITE_IDP_CLIENT_ID": "carne-pwa",
        "VITE_IDP_REDIRECT_URI": "",
        "DOMAIN": dominio,
        "KC_HOSTNAME": f"http://{ip}:{kc_p}",
    }) + env_set(APP_ENV, {
        "AUTH_ISSUER": issuer,
        "HTTP_PORT": http_p,
        "HTTPS_PORT": https_p,
        "CORS_ALLOWED_ORIGINS": (
            f"https://{ip}:{https_p},https://{dominio}:{https_p},"
            f"https://localhost:{https_p},http://localhost:5173"),
    })
    for c in cambios:
        log(f"  ~ {c}")
    if not cambios:
        log("  ✓ sin cambios")

    if not ops_readiness.check(log):
        log("✗ integración REAL incompleta — completa deploy/env/.env "
            "(pestaña Integración → Readiness) o vuelve a INTEGRACION_MODO=STUB")
        return False

    # 5) compose
    log("[5/5] Levantando stack…")
    args = COMPOSE_BASE + MODE_FILES["intranet"]
    if cfg.get("oidc_local", True):
        args += ["--profile", "idp"]
    if cfg.get("dev_ports"):
        args += ["-f", "docker-compose.dev.yml"]
    args += ["up", "-d", "--remove-orphans"]
    if cambios:
        args.append("--build")   # VITE_* van horneadas en la imagen de nginx
        log("  (rebuild: cambiaron argumentos VITE_* del frontend)")
    if run_cmd(args, cwd=DEPLOY, timeout=900) != 0:
        log("✗ docker compose falló — ver salida arriba")
        return False
    # ops.py / watchdog / respaldo reutilizan estos mismos overrides
    ops_core.save_state(modo="intranet", idp=bool(cfg.get("oidc_local", True)),
                        dev=bool(cfg.get("dev_ports")), mock=False, detenido=False)
    run_cmd(COMPOSE_BASE + ["restart", "nginx"], cwd=DEPLOY)

    # verificación (los contenedores tardan en bootear tras recreate)
    log("== Verificación ==")
    ok_local = http_ok(f"https://localhost:{https_p}/api/v1/health",
                       retries=15, delay=6)
    ok_ip = http_ok(f"https://{ip}:{https_p}/api/v1/health",
                    retries=3, delay=4)
    log(f"  health local :{https_p}→{'✓' if ok_local else '✗'}   "
        f"https://{ip}:{https_p}→{'✓' if ok_ip else '✗'}")
    if cfg.get("oidc_local", True):
        ok_kc = http_ok(f"http://localhost:{kc_p}/realms/tpi115/"
                        ".well-known/openid-configuration",
                        retries=5, delay=4)
        log(f"  keycloak :{kc_p} → {'✓' if ok_kc else '✗'}")

    # avisos si la IP no está cubierta por el cert
    sans = cert_sans()
    if sans is not None and ip not in sans:
        log("⚠ el cert NO cubre la IP actual — usa 'Regenerar cert' "
            "(y 'Actualizar Keycloak' si aplica)")
    elif sans is None:
        log("⚠ no se pudo leer deploy/certs/server.crt — verifica el cert "
            "con 'Regenerar cert' si el navegador marca error")
    return ok_local or ok_ip


def flow_internet(cfg, log):
    """Arranque modo INTERNET (dominio público + IdP institucional real).

    Diferencias con intranet: no hay VPN ni Keycloak local — el IdP es el
    del campus (idp.campus.dpdns.org) y las credenciales OIDC son las
    reales del client_secret. Los .env quedan con ENVIRONMENT=internet,
    INTEGRACION_MODO=REAL y CORS solo con el dominio público. El compose
    usa docker-compose.internet.yml (sin profile idp). La verificación es
    más laxa: si el DNS/cert del docente aún no están listos, el fallo de
    health es esperado y se informa sin abortar el flujo.
    """
    dominio = (cfg.get("dominio") or "").strip()
    idp = (cfg.get("idp_url") or "").strip().rstrip("/")
    realm = (cfg.get("realm") or "campus").strip()
    client_id = (cfg.get("client_id") or "").strip()
    secret = cfg.get("client_secret") or ""
    audience = (cfg.get("audience") or "").strip()
    http_p = cfg.get("puerto_http") or "80"
    https_p = cfg.get("puerto_https") or "443"

    log("== MODO INTERNET ==")
    if not dominio or "." not in dominio:
        log("✗ Dominio inválido")
        return False
    if not idp.startswith("https://"):
        log("⚠ el IdP debería ser https:// (se usará tal cual)")

    log("[1/4] Docker Desktop…")
    if not docker_ok():
        log("✗ Docker no responde — abre Docker Desktop")
        return False
    log("  ✓ docker ok")

    if cfg.get("check_dns", True):
        log("[2/4] DNS público…")
        try:
            ip = socket.gethostbyname(dominio)
            log(f"  {dominio} → {ip}")
        except Exception as e:
            log(f"  ✗ {dominio} no resuelve ({e}) — ¿registro A creado?")

    log("[3/4] Actualizando .env (modo internet)…")
    issuer = f"{idp}/realms/{realm}"
    cambios = env_set(ENV_FILE, {
        "HTTP_PORT": http_p,
        "HTTPS_PORT": https_p,
        "VITE_IDP_AUTHORIZE_URL":
            f"{issuer}/protocol/openid-connect/auth",
        "VITE_IDP_CLIENT_ID": client_id,
        "VITE_IDP_REDIRECT_URI": "",
        "DOMAIN": dominio,
    }) + env_set(APP_ENV, {
        "DOMAIN": dominio,
        "APP_FQDN": dominio,
        "ENVIRONMENT": "internet",
        "APP_ENV_MODE": "INTERNET",
        "APP_ENTORNO": "PRODUCCION",
        "AUTH_ISSUER": issuer,
        "AUTH_JWKS_URL":
            f"{issuer}/protocol/openid-connect/certs",
        "AUTH_AUDIENCE": audience,
        "AUTH_CLIENT_ID": client_id,
        "AUTH_CLIENT_SECRET": secret,
        "AUTH_REDIRECT_URI": f"https://{dominio}/",
        "IDENTIDAD_API_URL": f"{issuer}/protocol/openid-connect",
        "CORS_ALLOWED_ORIGINS": f"https://{dominio}",
        "INTEGRACION_MODO": "REAL",
        "HTTP_PORT": http_p,
        "HTTPS_PORT": https_p,
    })
    for c in cambios:
        log(f"  ~ {c}")
    if not cambios:
        log("  ✓ sin cambios")
    # Secretos que deben revisarse a mano en env/.env antes del corte real:
    # password de Postgres, client_secret del IdP y HMAC de los QR del carné.
    pendientes = [k for k, v in {
        "POSTGRES_PASSWORD": env_get(APP_ENV, "POSTGRES_PASSWORD"),
        "AUTH_CLIENT_SECRET": secret,
        "CARNE_QR_HMAC_SECRET": env_get(APP_ENV, "CARNE_QR_HMAC_SECRET"),
    }.items() if not v or "camb" in v or "<" in v or "secrets/" in v]
    if pendientes:
        log(f"  ⚠ secretos pendientes de revisar en env/.env: {', '.join(pendientes)}")

    if not ops_readiness.check(log):
        log("✗ integración REAL incompleta — completa deploy/env/.env "
            "(pestaña Integración → Readiness)")
        return False

    log("[4/4] Levantando stack (override internet)…")
    args = (COMPOSE_BASE + MODE_FILES["internet"] +
            ["up", "-d", "--remove-orphans", "--build"])
    if run_cmd(args, cwd=DEPLOY, timeout=900) != 0:
        log("✗ docker compose falló")
        return False
    ops_core.save_state(modo="internet", idp=False, dev=False, mock=False, detenido=False)
    run_cmd(COMPOSE_BASE + ["restart", "nginx"], cwd=DEPLOY)

    log("== Verificación ==")
    ok = http_ok(f"https://{dominio}/api/v1/health",
                 timeout=12, retries=5, delay=6)
    log(f"  https://{dominio}/api/v1/health → {'✓' if ok else '✗'}")
    if cfg.get("check_cert", True):
        sans = cert_sans()
        if sans is None:
            log("  ⚠ no se pudo leer deploy/certs/server.crt")
        elif dominio in sans:
            log("  ✓ el cert cubre el dominio")
        else:
            log("  ✗ el cert NO cubre el dominio — se necesita cert real "
                "(Let's Encrypt / credencial docente, proc. 01-02)")
    if not ok:
        log("  ℹ si el DNS/cert aún no están listos es normal — "
            "reintenta cuando el docente entregue los recursos")
    return ok


# --------------------------------------------------------------------- GUI
# Clase App: ventana tkinter principal. Todo el trabajo pesado corre en
# threads daemon que encolan mensajes en `q`; _poll_queue (each 100 ms)
# los vuelca al log/status sin bloquear la UI. El candado _ocupado
# serializa las operaciones de opslib (una a la vez).

class App(tk.Tk):
    """Ventana principal del arrancador (ttk.Notebook con 3 pestañas)."""

    def __init__(self):
        super().__init__()
        self.title("TPI115 · Arranque del servidor")
        self.geometry("820x720")
        self.minsize(720, 600)
        # Serializa operaciones opslib: si hay una en curso, _tarea avisa
        # y no lanza otra (evita dos `docker compose up` simultáneos).
        self._ocupado = threading.Lock()
        # Evento para detener el watchdog (None = apagado).
        self._wd_parar = None
        self._build()
        self._load_config()
        self.after(100, self._poll_queue)

    # ----- UI -----
    def _build(self):
        """Construye las 3 pestañas: Arranque (formularios+botones+log),
        Operación (opslib: stack, respaldo, pruebas, watchdog) e
        Integración (readiness REAL + conformidad de contrato)."""
        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="x", padx=6, pady=(6, 0))
        arranque = ttk.Frame(self.tabs)
        self.tabs.add(arranque, text="Arranque")
        self.tabs.add(self._tab_operacion(), text="Operación")
        self.tabs.add(self._tab_integracion(), text="Integración")

        # Selector de modo arriba de los formularios.
        top = ttk.Frame(arranque, padding=8)
        top.pack(fill="x")
        ttk.Label(top, text="Modo:").pack(side="left")
        self.mode = tk.StringVar(value="intranet")
        for m, txt in (("intranet", "INTRANET (VPN)"),
                       ("internet", "INTERNET (público)")):
            ttk.Radiobutton(top, text=txt, value=m, variable=self.mode,
                            command=self._switch_mode).pack(side="left", padx=6)

        # Un LabelFrame por modo; _switch_mode muestra solo el activo.
        self.frames = {}
        self.vars = {}
        for mode in ("intranet", "internet"):
            fr = ttk.LabelFrame(arranque, text="Configuración", padding=8)
            self.frames[mode] = fr
            self.vars[mode] = {}
            row = 0
            for key, label, default in FIELDS[mode]:
                ttk.Label(fr, text=label).grid(row=row, column=0, sticky="w", pady=2)
                var = tk.StringVar(value=default)
                self.vars[mode][key] = var
                e = ttk.Entry(fr, textvariable=var, width=52)
                e.grid(row=row, column=1, sticky="we", padx=6, pady=2)
                if key == "client_secret":
                    e.configure(show="*")   # enmascarar el secreto OIDC
                row += 1
            # extras propios de cada modo
            if mode == "intranet":
                ttk.Button(fr, text="Detectar IP",
                           command=self._detect_ip).grid(
                    row=row, column=1, sticky="w", padx=6, pady=2)
                row += 1
            chk_row = row
            for key, label, default in CHECKS[mode]:
                var = tk.BooleanVar(value=default)
                self.vars[mode][key] = var
                ttk.Checkbutton(fr, text=label, variable=var).grid(
                    row=chk_row, column=0, columnspan=2, sticky="w", pady=1)
                chk_row += 1
            fr.columnconfigure(1, weight=1)

        # Botonera inferior: INICIAR TODO (flujo completo) + utilidades.
        btns = ttk.Frame(arranque, padding=8)
        btns.pack(fill="x")
        self.btns = btns
        self.btn_go = ttk.Button(btns, text="▶  INICIAR TODO",
                                 command=self._start)
        self.btn_go.pack(side="left")
        ttk.Button(btns, text="Regenerar cert (mkcert)",
                   command=self._regen_cert).pack(side="left", padx=6)
        ttk.Button(btns, text="Actualizar Keycloak",
                   command=self._kc_update).pack(side="left", padx=6)
        ttk.Button(btns, text="Abrir app",
                   command=self._open_app).pack(side="right")

        # Widget de log (solo lectura, scroll, fuente monoespaciada).
        self.logw = scrolledtext.ScrolledText(self, state="disabled",
                                              font=("Consolas", 9), wrap="word")
        self.logw.pack(fill="both", expand=True, padx=8, pady=(0, 4))
        # Barra de estado inferior (última operación / resultado).
        self.status = tk.StringVar(value="Listo")
        ttk.Label(self, textvariable=self.status, relief="sunken",
                  anchor="w").pack(fill="x", side="bottom")

        self._switch_mode()

    def _botonera(self, padre, titulo, botones, columnas=4):
        """LabelFrame con una rejilla de botones (texto, comando) — reutilizable
        para las pestañas Operación e Integración."""
        fr = ttk.LabelFrame(padre, text=titulo, padding=8)
        fr.pack(fill="x", padx=8, pady=4)
        for i, (texto, cmd) in enumerate(botones):
            ttk.Button(fr, text=texto, command=cmd).grid(
                row=i // columnas, column=i % columnas, sticky="we", padx=4, pady=3)
        for c in range(columnas):
            fr.columnconfigure(c, weight=1)
        return fr

    def _tab_operacion(self):
        """Pestaña Operación: equivalente gráfico de `python scripts/ops.py`.
        Cada botón llama a la función opslib correspondiente dentro de
        _tarea (thread + candado). Incluye respaldo/restauración (proc. 09),
        cadena de pruebas, regresión UI y el watchdog de /health."""
        tab = ttk.Frame(self.tabs)
        self._botonera(tab, "Stack (equivale a `python scripts/ops.py …`)", [
            ("Estado / health", lambda: self._tarea("health", lambda: ops_stack.health(log, retries=3))),
            ("Contenedores (ps)", lambda: self._tarea("ps", lambda: ops_stack.ps(log))),
            ("Logs (últimas 80)", lambda: self._tarea("logs", lambda: ops_stack.logs(None, 80, False, log))),
            ("Reiniciar apps", lambda: self._tarea("restart", lambda: ops_stack.restart(None, log))),
            ("Migrar BD (alembic)", lambda: self._tarea("migrate", lambda: ops_stack.migrate(log))),
            ("Re-sembrar datos…", self._seed),
            ("Panel monitor :8090", self._monitor),
            ("Detener stack", self._down),
        ])
        # Respaldo: destino backups/ (contiene secretos -> gitignored).
        fr = self._botonera(tab, "Respaldo (proc. 09) — carpeta backups/, contiene secretos", [
            ("Respaldar ahora", self._backup),
            ("Restaurar…", self._restore),
            ("Abrir carpeta", lambda: abrir_ruta(ops_backup.destino_base())),
        ])
        ttk.Label(fr, text="Conservar últimos:").grid(row=0, column=3, sticky="e")
        self.conservar = tk.StringVar(value="14")
        ttk.Entry(fr, textvariable=self.conservar, width=5).grid(row=0, column=4, padx=4)
        fr2 = self._botonera(tab, "Pruebas y vigilancia", [
            ("Cadena de pruebas", lambda: self._tarea("test", lambda: ops_pruebas.todo(log))),
            ("Regresión UI (Playwright)", lambda: self._tarea("ui", lambda: ops_pruebas.ui(log))),
        ])
        # Watchdog: hilo que sondea /health cada 60 s y reinicia apps caídas.
        self.wd = tk.BooleanVar(value=False)
        ttk.Checkbutton(fr2, text="Watchdog: vigilar /health y recuperar", variable=self.wd,
                        command=self._watchdog).grid(row=0, column=2, columnspan=2, sticky="w", padx=8)
        return tab

    def _tab_integracion(self):
        """Pestaña Integración: validación previa al corte a
        INTEGRACION_MODO=REAL — readiness del .env actual y 'como REAL',
        ensayo con mock de los sistemas externos y conformidad de contrato
        de las APIs ofrecidas/consumidas (manual de integración §6)."""
        tab = ttk.Frame(self.tabs)
        self._botonera(tab, "Antes del corte a INTEGRACION_MODO=REAL", [
            ("Readiness (.env actual)", lambda: self._tarea("readiness", lambda: ops_readiness.check(log))),
            ("Readiness como REAL", lambda: self._tarea(
                "readiness", lambda: ops_readiness.check(log, "REAL", True))),
            ("Ensayo con mock", lambda: self._tarea("ensayo", lambda: ops_integracion.ensayo(log))),
        ], columnas=3)
        self._botonera(tab, "Conformidad de contrato (manual de integración §6)", [
            ("APIs que ofrecemos", lambda: self._tarea(
                "integración", lambda: ops_integracion.check(log, ("ofrecidas",)))),
            ("APIs que consumimos", lambda: self._tarea(
                "integración", lambda: ops_integracion.check(log, ("consumidas", "catalogo")))),
            ("Chequeo completo", lambda: self._tarea("integración", lambda: ops_integracion.check(log))),
            ("Abrir informes", lambda: abrir_ruta(ROOT / "reportes")),
        ])
        ttk.Label(tab, padding=8, justify="left", foreground="#555", text=(
            "«Consumimos» usa las URL y tokens de deploy/env/.env (los de los otros grupos).\n"
            "«Ensayo con mock» levanta un simulador interno de esos sistemas: valida nuestro\n"
            "cliente REAL sin depender de sus entregas. No modifica el .env.")).pack(anchor="w")
        return tab

    def _switch_mode(self):
        """Muestra el formulario del modo activo (intranet|internet)."""
        m = self.mode.get()
        for mode, fr in self.frames.items():
            fr.pack_forget()
        self.frames[m].pack(fill="both", expand=True, padx=8, pady=4, before=self.btns)
        self._log("— modo %s —" % m.upper())

    # ----- config -----
    def _load_config(self):
        """Restaura launcher/config.json en los StringVar/BooleanVar."""
        try:
            cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except Exception:
            return
        self.mode.set(cfg.get("mode", "intranet"))
        for mode, vars_ in self.vars.items():
            for key, var in vars_.items():
                if key in cfg.get(mode, {}):
                    var.set(cfg[mode][key])
        self._switch_mode()

    def _save_config(self):
        """Persiste el estado actual de la GUI en config.json."""
        cfg = {"mode": self.mode.get()}
        for mode, vars_ in self.vars.items():
            cfg[mode] = {k: (v.get() if isinstance(v, tk.StringVar) else bool(v))
                         for k, v in vars_.items()}
        try:
            CONFIG_FILE.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        except OSError:
            pass

    def _cfg(self, mode=None):
        """Diccionario plano {clave: valor} del modo indicado (o el activo)
        a partir de las variables de la GUI — lo que reciben los flujos."""
        mode = mode or self.mode.get()
        out = {}
        for k, v in self.vars[mode].items():
            out[k] = v.get() if isinstance(v, tk.StringVar) else bool(v)
        return out

    # ----- acciones -----
    def _log(self, msg):
        """Append al widget de log y autoscroll al final."""
        self.logw.configure(state="normal")
        self.logw.insert("end", msg + "\n")
        self.logw.see("end")
        self.logw.configure(state="disabled")

    def _detect_ip(self):
        """Botón 'Detectar IP': vuelca la primera IP 10.77.x.x al campo."""
        ips = detect_vpn_ips()
        if ips:
            self.vars["intranet"]["ip_vpn"].set(ips[0])
            self._log(f"IP detectada: {', '.join(ips)}")
        else:
            self._log("No se detectó IP 10.77.x — ¿VPN conectada?")

    def _regen_cert(self):
        """Botón 'Regenerar cert': mkcert con la IP/dominio actuales
        (solo intranet; internet usa cert real del docente)."""
        if self.mode.get() != "intranet":
            self._log("El modo internet usa cert real — no mkcert")
            return
        cfg = self._cfg()
        ip = cfg.get("ip_vpn") or "10.77.2.10"
        dominio = cfg.get("dominio") or ""
        threading.Thread(target=regen_cert,
                         args=(ip, dominio, log), daemon=True).start()

    def _kc_update(self):
        """Botón 'Actualizar Keycloak': registra las redirect URIs del
        dominio/puerto actuales en el client carne-pwa del Keycloak local
        (Admin API) y las añade a keycloak_setup.py."""
        if self.mode.get() != "intranet":
            self._log("Keycloak local solo aplica a intranet")
            return
        cfg = self._cfg()
        ip = cfg.get("ip_vpn") or "10.77.2.10"
        https_p = cfg.get("puerto_https") or "9443"
        dominio = cfg.get("dominio") or f"{ip}.nip.io"
        uris = [f"https://{ip}:{https_p}/*",
                f"https://{dominio}:{https_p}/*",
                "https://localhost:9443/*"]

        def work():
            update_setup_script(uris, log)
            kc_add_redirect_uris("http://localhost:8081", "tpi115",
                                 "carne-pwa", uris, log)
        threading.Thread(target=work, daemon=True).start()

    def _open_app(self):
        """Botón 'Abrir app': lanza el navegador en la URL del modo activo
        (https://dominio|ip:puerto para intranet, https://dominio internet)."""
        cfg = self._cfg()
        if self.mode.get() == "intranet":
            dominio = (cfg.get("dominio") or "").strip()
            https_p = cfg.get("puerto_https") or "9443"
            host = dominio or (cfg.get("ip_vpn") or "10.77.2.10")
            if ":" not in host:
                host = f"{host}:{https_p}"
        else:
            host = cfg.get("dominio") or "localhost"
        webbrowser_open(f"https://{host}")

    def _tarea(self, nombre, fn):
        """Ejecuta una operación de opslib en segundo plano (una a la vez).

        `fn` es un callable que recibe `log` (o closure) y devuelve truthy
        si salió bien. El candado _ocupado rechaza la segunda operación si
        hay una en curso; el resultado va a la barra de estado y al log.
        """
        if not self._ocupado.acquire(blocking=False):
            self._log("… hay otra operación en curso; espera a que termine")
            return
        set_status(f"{nombre}…")

        def work():
            try:
                ok = fn()
                set_status(f"✔ {nombre}" if ok else f"✘ {nombre} terminó con fallos")
            except Exception as e:
                log(f"✗ excepción: {e}")
                set_status(f"✘ {nombre}: error")
            finally:
                self._ocupado.release()
        threading.Thread(target=work, daemon=True).start()

    def _down(self):
        """Botón 'Detener stack': confirmación + apaga watchdog + down."""
        if messagebox.askyesno("Detener", "¿Detener el stack? El sitio dejará de responder "
                               "(los datos se conservan)."):
            self.wd.set(False)
            self._watchdog()
            self._tarea("down", lambda: ops_stack.down(log))

    def _monitor(self):
        """Botón 'Panel monitor': lanza monitor/ en un contenedor efímero
        en la red backend (equivale a `ops monitor`) y abre :8090."""
        self._tarea("monitor", lambda: ops_monitor.monitor(log))

    def _seed(self):
        """Botón 'Re-sembrar': confirma (BORRA datos) y re-siembra el seed."""
        if messagebox.askyesno("Re-sembrar", "El seed BORRA todos los datos actuales y carga los "
                               "de prueba.\n\n¿Continuar?", icon="warning"):
            self._tarea("seed", lambda: ops_stack.seed(log))

    def _backup(self):
        """Botón 'Respaldar ahora': dump + config + certs a backups/."""
        try:
            n = max(0, int(self.conservar.get()))
        except ValueError:
            n = 14
        self._tarea("respaldo", lambda: ops_backup.backup(log, n) is not None)

    def _restore(self):
        """Botón 'Restaurar…': file dialog -> confirmación destructiva ->
        restaura el .dump elegido (guarda respaldo de seguridad antes)."""
        base = ops_backup.destino_base()
        ruta = filedialog.askopenfilename(
            title="Elegir respaldo (tpi115.dump)", initialdir=str(base) if base.exists() else None,
            filetypes=[("Dump de PostgreSQL", "*.dump"), ("Todos", "*.*")])
        if not ruta:
            return
        if messagebox.askyesno("Restaurar", f"Se REEMPLAZARÁN todos los datos por los de\n{ruta}\n\n"
                               "Antes se guarda un respaldo de seguridad. ¿Continuar?", icon="warning"):
            self._tarea("restauración", lambda: ops_backup.restore(ruta, log, confirmar=True))

    def _watchdog(self):
        """Checkbox watchdog: arranca/detiene el hilo vigilante de /health."""
        if self.wd.get() and self._wd_parar is None:
            self._wd_parar = threading.Event()
            self._log("watchdog activo: comprueba /health cada 60 s")
            threading.Thread(target=ops_stack.watchdog, daemon=True,
                             kwargs={"log": log, "parar": self._wd_parar}).start()
        elif not self.wd.get() and self._wd_parar is not None:
            self._wd_parar.set()
            self._wd_parar = None
            self._log("watchdog detenido")

    def _start(self):
        """Botón 'INICIAR TODO': guarda config, deshabilita el botón y lanza
        el flujo del modo activo en un thread (la GUI sigue respondiendo)."""
        self._save_config()
        mode = self.mode.get()
        cfg = self._cfg(mode)
        self.btn_go.configure(state="disabled")
        flow = flow_intranet if mode == "intranet" else flow_internet

        def work():
            try:
                ok = flow(cfg, log)
                set_status("✔ completado" if ok else "✘ terminó con fallos")
            except Exception as e:
                log(f"✗ excepción: {e}")
                set_status("✘ error")
            finally:
                q.put(("done", None))
        threading.Thread(target=work, daemon=True).start()

    # ----- cola GUI -----
    def _poll_queue(self):
        """Drena la cola `q` cada 100 ms: mensajes 'log'/'status'/'done'/
        'set_ip' encolados por los threads hacia los widgets tk (que solo
        pueden tocarse desde el hilo principal)."""
        try:
            while True:
                kind, val = q.get_nowait()
                if kind == "log":
                    self._log(val)
                elif kind == "status":
                    self.status.set(val)
                elif kind == "done":
                    self.btn_go.configure(state="normal")
                elif kind == "set_ip":
                    self.vars["intranet"]["ip_vpn"].set(val)
        except queue.Empty:
            pass
        self.after(100, self._poll_queue)


def webbrowser_open(url):
    """Abre una URL en el navegador por defecto (import perezoso)."""
    import webbrowser
    webbrowser.open(url)


def abrir_ruta(ruta):
    """Abre una carpeta/archivo con la app por defecto del SO
    (os.startfile en Windows, open/xdg-open en macOS/Linux)."""
    ruta = Path(ruta)
    ruta.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        os.startfile(str(ruta))                      # noqa: S606
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(ruta)])


def auto(watchdog=False, intentos=3):
    """Arranque desatendido con la configuración guardada (tarea programada
    al iniciar sesión de Windows — ver scripts/windows/Instalar-Tareas.bat).

    Espera a que Docker Desktop esté listo (hasta 10 min, porque tarda tras
    el login), ejecuta el flujo del modo guardado con reintentos y,
    opcionalmente (--watchdog), se queda vigilando /health. Todo el log va
    a stdout y a launcher/auto.log con timestamp.
    """
    global log
    registro = Path(__file__).resolve().parent / "auto.log"

    # Redefine log para modo consola: print + append a auto.log (la GUI no
    # existe aquí, así que no hay cola que drenar).
    def log(msg):                                    # noqa: F811
        linea = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
        try:
            print(linea, flush=True)
        except (UnicodeEncodeError, OSError):
            pass
        try:
            with registro.open("a", encoding="utf-8") as f:
                f.write(linea + "\n")
        except OSError:
            pass

    try:
        cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        log("✗ no hay launcher/config.json — abre la GUI una vez y pulsa INICIAR TODO")
        return 1
    mode = cfg.get("mode", "intranet")
    # Defaults de FIELDS+CHECKS sobreescritos por lo guardado en config.json.
    valores = {k: d for k, _, d in FIELDS[mode]}
    valores.update({k: d for k, _, d in CHECKS[mode]})
    valores.update(cfg.get(mode, {}))
    flow = flow_intranet if mode == "intranet" else flow_internet

    log(f"== arranque automático ({mode}) ==")
    for i in range(60):                              # Docker Desktop tarda tras el login
        if docker_ok():
            break
        if i == 0:
            log("esperando a Docker (hasta 10 min)…")
        time.sleep(10)
    ok = False
    for n in range(1, intentos + 1):
        try:
            ok = flow(valores, log)
        except Exception as e:
            log(f"✗ excepción: {e}")
        if ok:
            break
        if n < intentos:
            log(f"reintento {n + 1}/{intentos} en 30 s…")
            time.sleep(30)
    log("✔ stack arriba" if ok else "✘ no se pudo levantar el stack")
    if watchdog:
        ops_stack.watchdog(log=log)
    return 0 if ok else 1


# Cola global de mensajes GUI <- threads. Se define al final del módulo
# porque `log`/`set_status` la referencian pero los threads la usan en
# runtime (tras mainloop).
q = queue.Queue()

if __name__ == "__main__":
    # --auto [--watchdog]: modo desatendido (tarea programada); sin flags, GUI.
    if "--auto" in sys.argv[1:]:
        sys.exit(auto(watchdog="--watchdog" in sys.argv[1:]))
    app = App()
    app.mainloop()
