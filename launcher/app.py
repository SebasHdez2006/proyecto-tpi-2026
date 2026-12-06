#!/usr/bin/env python3
"""TPI115 — Arrancador del servidor (modos INTRANET e INTERNET).

GUI tkinter sin dependencias externas (solo stdlib). Automatiza lo que
cambia en cada encendido del PC o despliegue (proc. 17):

  INTRANET : conecta la VPN, detecta/actualiza la IP 10.77.2.x en los .env,
             levanta el stack con Keycloak (--profile idp) y verifica.
  INTERNET : prepara dominio + IdP reales en los .env, levanta el stack con
             el override internet (sin VPN ni Keycloak local) y verifica.

Los campos se guardan en launcher/config.json (gitignored).
Uso:  python launcher/app.py
"""

import json
import os
import queue
import re
import shutil
import socket
import ssl
import subprocess
import threading
import time
import tkinter as tk
import urllib.parse
import urllib.request
from pathlib import Path
from tkinter import scrolledtext, ttk

ROOT = Path(__file__).resolve().parent.parent
DEPLOY = ROOT / "deploy"
ENV_FILE = DEPLOY / ".env"                  # interpolación de compose (${VAR})
APP_ENV = DEPLOY / "env" / ".env"           # env_file de los contenedores
ENV_INTERNET = DEPLOY / "env" / ".env.internet"   # plantilla modo internet
CERTS = DEPLOY / "certs"
SETUP_SCRIPT = ROOT / "scripts" / "oidc" / "keycloak_setup.py"
CONFIG_FILE = Path(__file__).resolve().parent / "config.json"

COMPOSE_BASE = ["docker", "compose", "-f", "docker-compose.yml"]
MODE_FILES = {
    "intranet": ["-f", "docker-compose.intranet.yml"],
    "internet": ["-f", "docker-compose.internet.yml"],
}

# Campos por modo: (clave_config, etiqueta, default)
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

def log(msg):
    q.put(("log", msg))


def set_status(msg):
    q.put(("status", msg))


def detect_vpn_ips():
    """IPs 10.77.x.x de adaptadores con IPv4 (ignora DNS/gateway .1)."""
    try:
        out = subprocess.run(["ipconfig"], capture_output=True, text=True,
                             encoding="utf-8", errors="replace",
                             timeout=15).stdout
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
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            m = re.match(rf"^\s*{re.escape(key)}\s*=\s*(.*)$", line)
            if m:
                return m.group(1).strip()
    except OSError:
        pass
    return ""


SECRET_KEYS = re.compile(r"SECRET|PASSWORD|TOKEN|HMAC|KEY", re.I)


def env_set(path, updates):
    """Actualiza/añade KEY=value preservando comentarios. Devuelve cambios.

    Los valores de claves sensibles se enmascaran en el log de cambios.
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
    for k, v in updates.items():
        if k not in seen:
            out.append(f"{k}={v}")
            changed.append(f"{k}: (nuevo) -> {show(k, v)}")
    if changed:
        shutil.copy2(path, path.with_suffix(path.suffix + ".bak"))
        path.write_text("\n".join(out) + "\n", encoding="utf-8")
    return changed


def run_cmd(args, cwd=None, env_extra=None, timeout=600):
    """Lanza comando y vuelca su salida al log. Devuelve exit code."""
    log(f"$ {' '.join(str(a) for a in args)}")
    env = dict(os.environ, **(env_extra or {}))
    try:
        p = subprocess.Popen([str(a) for a in args], cwd=cwd, env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding="utf-8", errors="replace")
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
    """GET esperando 2xx/3xx. Reintenta `retries` veces cada `delay`s
    (los contenedores tardan ~30-60s en levantar tras un recreate)."""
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
    return run_cmd_quiet(["docker", "info"]) == 0


def run_cmd_quiet(args, timeout=30):
    try:
        return subprocess.run([str(a) for a in args], capture_output=True,
                              timeout=timeout).returncode
    except Exception:
        return 1


def vpn_connect(cfg, log):
    exe = cfg.get("vpncmd") or r"C:\Program Files\SoftEther VPN Client\vpncmd.exe"
    cuenta = cfg.get("cuenta_vpn") or "g2_david_hernandez"
    if not Path(exe).exists():
        log(f"⚠ vpncmd no existe en {exe} — conecta la VPN manualmente")
        return False
    r = subprocess.run([exe, "/CLIENT", "/CMD", f"AccountConnect {cuenta}"],
                       capture_output=True, text=True, timeout=90,
                       encoding="utf-8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    for line in out.strip().splitlines()[-4:]:
        log(f"  vpncmd: {line.strip()}")
    return r.returncode == 0


def cert_sans():
    """SANs del cert actual vía openssl (o None si no se puede leer)."""
    crt = CERTS / "server.crt"
    if not crt.exists() or not shutil.which("openssl"):
        return None
    try:
        out = subprocess.run(["openssl", "x509", "-in", str(crt), "-noout",
                              "-ext", "subjectAltName"],
                             capture_output=True, text=True,
                             encoding="utf-8", errors="replace",
                             timeout=15).stdout
        return out
    except Exception:
        return None


def regen_cert(ip, dominio, log):
    """Regenera el cert mkcert cubriendo IP + nip.io + dominio + localhost."""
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
                       encoding="utf-8", errors="replace")
    log((r.stdout + r.stderr).strip()[-600:])
    ok = r.returncode == 0 and cert.exists() and key.exists()
    if ok:
        log("✓ cert regenerado — recuerda `docker compose restart nginx` si ya estaba up")
    return ok


# ------------------------------------------------------- Keycloak Admin API

def _kc_req(base, path, method="GET", token=None, data=None):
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
    lo usa para el bootstrap; sin él Keycloak queda con admin/admin)."""
    return (os.environ.get("KC_ADMIN_USER") or env_get(ENV_FILE, "KC_ADMIN") or "admin",
            os.environ.get("KC_ADMIN_PASSWORD") or env_get(ENV_FILE, "KC_ADMIN_PASSWORD") or "admin")


def kc_add_redirect_uris(kc_base, realm, client_id, uris, log):
    """Añade redirect URIs al client del realm vía Admin API (idempotente)."""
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
    """Mantiene REDIRECT_URIS de keycloak_setup.py al día (mejor esfuerzo)."""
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

def flow_intranet(cfg, log):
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
    pendientes = [k for k, v in {
        "POSTGRES_PASSWORD": env_get(APP_ENV, "POSTGRES_PASSWORD"),
        "AUTH_CLIENT_SECRET": secret,
        "CARNE_QR_HMAC_SECRET": env_get(APP_ENV, "CARNE_QR_HMAC_SECRET"),
    }.items() if not v or "camb" in v or "<" in v or "secrets/" in v]
    if pendientes:
        log(f"  ⚠ secretos pendientes de revisar en env/.env: {', '.join(pendientes)}")

    log("[4/4] Levantando stack (override internet)…")
    args = (COMPOSE_BASE + MODE_FILES["internet"] +
            ["up", "-d", "--remove-orphans", "--build"])
    if run_cmd(args, cwd=DEPLOY, timeout=900) != 0:
        log("✗ docker compose falló")
        return False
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

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("TPI115 · Arranque del servidor")
        self.geometry("760x640")
        self.minsize(680, 560)
        self._build()
        self._load_config()
        self.after(100, self._poll_queue)

    # ----- UI -----
    def _build(self):
        top = ttk.Frame(self, padding=8)
        top.pack(fill="x")
        ttk.Label(top, text="Modo:").pack(side="left")
        self.mode = tk.StringVar(value="intranet")
        for m, txt in (("intranet", "INTRANET (VPN)"),
                       ("internet", "INTERNET (público)")):
            ttk.Radiobutton(top, text=txt, value=m, variable=self.mode,
                            command=self._switch_mode).pack(side="left", padx=6)

        self.frames = {}
        self.vars = {}
        for mode in ("intranet", "internet"):
            fr = ttk.LabelFrame(self, text="Configuración", padding=8)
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
                    e.configure(show="*")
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

        btns = ttk.Frame(self, padding=8)
        btns.pack(fill="x")
        self.btn_go = ttk.Button(btns, text="▶  INICIAR TODO",
                                 command=self._start)
        self.btn_go.pack(side="left")
        ttk.Button(btns, text="Regenerar cert (mkcert)",
                   command=self._regen_cert).pack(side="left", padx=6)
        ttk.Button(btns, text="Actualizar Keycloak",
                   command=self._kc_update).pack(side="left", padx=6)
        ttk.Button(btns, text="Abrir app",
                   command=self._open_app).pack(side="right")

        self.logw = scrolledtext.ScrolledText(self, state="disabled",
                                              font=("Consolas", 9), wrap="word")
        self.logw.pack(fill="both", expand=True, padx=8, pady=(0, 4))
        self.status = tk.StringVar(value="Listo")
        ttk.Label(self, textvariable=self.status, relief="sunken",
                  anchor="w").pack(fill="x", side="bottom")

        for mode, fr in self.frames.items():
            fr.pack(fill="both", expand=True, padx=8, pady=4)
        self._switch_mode()

    def _switch_mode(self):
        m = self.mode.get()
        for mode, fr in self.frames.items():
            fr.pack_forget()
        self.frames[m].pack(fill="both", expand=True, padx=8, pady=4)
        self._log("— modo %s —" % m.upper())

    # ----- config -----
    def _load_config(self):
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
        cfg = {"mode": self.mode.get()}
        for mode, vars_ in self.vars.items():
            cfg[mode] = {k: (v.get() if isinstance(v, tk.StringVar) else bool(v))
                         for k, v in vars_.items()}
        try:
            CONFIG_FILE.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        except OSError:
            pass

    def _cfg(self, mode=None):
        mode = mode or self.mode.get()
        out = {}
        for k, v in self.vars[mode].items():
            out[k] = v.get() if isinstance(v, tk.StringVar) else bool(v)
        return out

    # ----- acciones -----
    def _log(self, msg):
        self.logw.configure(state="normal")
        self.logw.insert("end", msg + "\n")
        self.logw.see("end")
        self.logw.configure(state="disabled")

    def _detect_ip(self):
        ips = detect_vpn_ips()
        if ips:
            self.vars["intranet"]["ip_vpn"].set(ips[0])
            self._log(f"IP detectada: {', '.join(ips)}")
        else:
            self._log("No se detectó IP 10.77.x — ¿VPN conectada?")

    def _regen_cert(self):
        if self.mode.get() != "intranet":
            self._log("El modo internet usa cert real — no mkcert")
            return
        cfg = self._cfg()
        ip = cfg.get("ip_vpn") or "10.77.2.10"
        dominio = cfg.get("dominio") or ""
        threading.Thread(target=regen_cert,
                         args=(ip, dominio, log), daemon=True).start()

    def _kc_update(self):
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

    def _start(self):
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
    import webbrowser
    webbrowser.open(url)


q = queue.Queue()

if __name__ == "__main__":
    app = App()
    app.mainloop()
