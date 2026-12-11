"""Readiness para INTEGRACION_MODO=REAL: detecta ANTES de arrancar la
configuración que en ejecución solo aparecería como 503 por endpoint."""
import socket
from urllib.parse import urlsplit

from . import core
from .core import APP_ENV

# (integración, grupo responsable, clave INTEGRACION_MODO_REAL, variable URL,
#  variable token, obligatoria)
INTEGRACIONES = [
    ("INT-06 cuentas", "Identidad (grupos 1 y 3)", "IDENTIDAD",
     "IDENTIDAD_CUENTAS_API_URL", "IDENTIDAD_API_TOKEN", True),
    ("INT-07 catálogos", "Catálogos (grupos 1 y 3)", "CATALOGOS",
     "CATALOGOS_API_URL", "CATALOGOS_API_TOKEN", True),
    ("INT-01 solvencia", "Colecturía", "COLECTURIA",
     "COLECTURIA_API_URL", "COLECTURIA_API_TOKEN", True),
    ("INT-02 multas", "Biblioteca", "BIBLIOTECA",
     "BIBLIOTECA_API_URL", "BIBLIOTECA_API_TOKEN", True),
    # Proceso de grado solo CONSUME nuestra API (INT-05): no se le llama.
    ("INT-05 proceso de grado", "Proceso de grado", "PROCESO_GRADO",
     "PROCESO_GRADO_API_URL", "PROCESO_GRADO_API_TOKEN", False),
]
CLAVES_REAL = {i[2] for i in INTEGRACIONES}
OIDC_VARS = ["AUTH_ISSUER", "AUTH_JWKS_URL", "IDENTIDAD_API_URL", "AUTH_CLIENT_ID", "AUTH_CLIENT_SECRET"]

ERROR, AVISO, OK = "ERROR", "AVISO", "OK"


def _vacio(v):
    """True si la variable falta, está vacía o aún tiene un placeholder."""
    return not v or bool(core.PLACEHOLDER.search(v))


def _alcanzable(url, timeout=3):
    """True si el host:puerto de la URL acepta una conexión TCP."""
    u = urlsplit(url)
    if not u.hostname:
        return False
    try:
        with socket.create_connection((u.hostname, u.port or (443 if u.scheme == "https" else 80)),
                                      timeout=timeout):
            return True
    except OSError:
        return False


def evaluar(env=None, modo_objetivo=None, red=False):
    """Lista de (nivel, variable, mensaje). `modo_objetivo` permite evaluar
    «qué faltaría si pasara a REAL» aunque el .env siga en STUB."""
    env = core.parse_env(APP_ENV) if env is None else env
    modo = (modo_objetivo or env.get("INTEGRACION_MODO", "STUB")).upper()
    entorno = env.get("APP_ENTORNO", "DESARROLLO").upper()
    h = []
    if modo not in ("STUB", "REAL"):
        h.append((ERROR, "INTEGRACION_MODO", f"valor inválido {modo!r} (REAL | STUB)"))
    if entorno == "PRODUCCION" and modo == "STUB":
        h.append((ERROR, "INTEGRACION_MODO", "STUB está prohibido con APP_ENTORNO=PRODUCCION: "
                  "el backend lo ignora y todas las integraciones darían 503"))
    # Servicios forzados a REAL aunque el modo global sea STUB
    # (INTEGRACION_MODO_REAL, lista separada por comas — integración gradual).
    reales = {s.strip().upper() for s in env.get("INTEGRACION_MODO_REAL", "").split(",") if s.strip()}
    for s in sorted(reales - CLAVES_REAL):
        h.append((AVISO, "INTEGRACION_MODO_REAL", f"{s!r} no es una clave válida "
                  f"({', '.join(sorted(CLAVES_REAL))}) — se ignora"))
    solo_stub = modo != "REAL" and not reales
    if solo_stub:
        h.append((OK, "INTEGRACION_MODO", "STUB: no se llama a ningún sistema externo"))
        return h

    for var in OIDC_VARS:
        if modo == "REAL" and _vacio(env.get(var, "")):
            h.append((ERROR, var, "vacía — el login OIDC (INT-04) fallará; la entrega el grupo de Identidad"))
    for nombre, grupo, servicio, v_url, v_tok, obligatoria in INTEGRACIONES:
        # Con modo global STUB solo se revisan los servicios activados en
        # INTEGRACION_MODO_REAL; con REAL global se revisan todos.
        if modo != "REAL" and servicio not in reales:
            continue
        url, tok = env.get(v_url, ""), env.get(v_tok, "")
        if _vacio(url):
            if obligatoria:
                h.append((ERROR, v_url, f"vacía — {nombre} responderá 503. Entrega pendiente de: {grupo}"))
            continue
        if urlsplit(url).scheme not in ("http", "https") or not urlsplit(url).hostname:
            h.append((ERROR, v_url, f"no es una URL http(s) válida ({nombre})"))
            continue
        if url.endswith("/"):
            h.append((AVISO, v_url, "termina en '/': las rutas se concatenan como <URL>/recurso"))
        if _vacio(tok):
            h.append((AVISO if not obligatoria else ERROR, v_tok,
                      f"vacío — {nombre} se llamaría sin Authorization. Entrega pendiente de: {grupo}"))
        if red and not _alcanzable(url):
            h.append((AVISO, v_url, f"{urlsplit(url).netloc} no acepta conexiones desde este equipo "
                      "(normal si el nombre solo resuelve dentro de Docker/VPN)"))
        elif not any(x[1] in (v_url, v_tok) for x in h):
            h.append((OK, v_url, f"{nombre} configurada"))
    if env.get("APP_ENV_MODE", "").upper() == "INTERNET":
        for _, _, _, v_url, _, _ in INTEGRACIONES:
            if env.get(v_url, "").startswith("http://"):
                h.append((AVISO, v_url, "http:// en modo INTERNET (se espera https)"))
    return h


def reportar(hallazgos, log=print):
    """Imprime el informe. Devuelve True si no hay ERROR."""
    icono = {ERROR: "✗", AVISO: "⚠", OK: "✓"}
    for nivel, var, msg in hallazgos:
        log(f"  {icono[nivel]} {var}: {msg}")
    errores = sum(1 for x in hallazgos if x[0] == ERROR)
    avisos = sum(1 for x in hallazgos if x[0] == AVISO)
    if errores:
        log(f"✗ NO listo para REAL: {errores} error(es), {avisos} aviso(s)")
    else:
        log(f"✓ configuración lista ({avisos} aviso(s))")
    return errores == 0


def check(log=print, modo_objetivo=None, red=False, env_path=None):
    """Punto de entrada de `ops readiness`."""
    env = core.parse_env(env_path or APP_ENV)
    if not env:
        log(f"✗ no existe {env_path or APP_ENV} — ejecuta `ops init`")
        return False
    log(f"Readiness de integración — INTEGRACION_MODO={env.get('INTEGRACION_MODO', 'STUB')}"
        + (f" (evaluando como {modo_objetivo})" if modo_objetivo else ""))
    return reportar(evaluar(env, modo_objetivo, red), log)
