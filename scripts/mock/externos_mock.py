#!/usr/bin/env python3
"""Mock de los sistemas de los demás grupos (solo stdlib).

Implementa EXACTAMENTE los contratos que este sistema consume (manual de
integración §3), para ensayar INTEGRACION_MODO=REAL antes de que los grupos
entreguen, y como especificación ejecutable para ellos:

  INT-01  GET  /colecturia/solvencia?identificador=&rol=&tipo_tramite=
  INT-02  GET  /biblioteca/multas?identificador=
  INT-06  POST /identidad/cuentas                      {identificador,nombre,correo,rol}
          POST /identidad/cuentas/{sub}/inactivacion
  INT-07  GET  /catalogos/facultades | /escuelas?facultad= | /carreras?facultad=|escuela=

Todas exigen `Authorization: Bearer <MOCK_TOKEN>`. Los escenarios de
solvencia/multas salen del mismo stubs_map.json que usa el modo STUB, y el
catálogo es el oficial UES (docs/anexos/catalogo_ues.json, 2 niveles).

NUNCA usar en producción: no hay datos reales detrás.
"""
import json
import os
import re
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

_AQUI = Path(__file__).resolve()
ROOT = _AQUI.parents[2] if len(_AQUI.parents) > 2 else _AQUI.parent
# Token bearer que el mock exige en cada endpoint (salvo /health).
TOKEN = os.environ.get("MOCK_TOKEN", "mock-token")
# Mismos archivos de datos que usa el backend en modo STUB.
STUBS = Path(os.environ.get("STUBS_MAP_PATH", ROOT / "database" / "stubs" / "stubs_map.json"))
CATALOGO = Path(os.environ.get("CATALOGO_PATH", ROOT / "docs" / "anexos" / "catalogo_ues.json"))
# Simulación de latencia/timeout del sistema externo (escenario 'timeout').
TIMEOUT_S = float(os.environ.get("MOCK_TIMEOUT_S", "8"))
CUENTAS = {}       # identificador -> {"sub", "activa"}  (cuentas creadas por INT-06)


def _json(path, default):
    """Lee un JSON del disco; devuelve `default` si falta o está corrupto."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _escenario(servicio, identificador):
    """Escenario stub para (servicio, identificador): 'solvente', 'deuda_*',
    'multa_pendiente' o 'timeout' según stubs_map.json."""
    fila = _json(STUBS, {}).get("stubs", {}).get(identificador, {})
    return fila.get(servicio, "solvente" if servicio == "colecturia" else "sin_multa")


class Handler(BaseHTTPRequestHandler):
    """Maneja los endpoints del contrato de integración (GET/POST)."""
    server_version = "tpi115-mock-externos/1"

    def log_message(self, fmt, *args):
        sys.stderr.write("mock %s %s\n" % (self.address_string(), fmt % args))

    def _send(self, status, body):
        """Responde JSON con Content-Type y propaga X-Request-Id si viene."""
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        rid = self.headers.get("X-Request-Id")
        if rid:
            self.send_header("X-Request-Id", rid)
        self.end_headers()
        self.wfile.write(data)

    def _autorizado(self):
        """Exige Bearer TOKEN; responde 401 y devuelve False si no pasa."""
        if self.headers.get("Authorization") == f"Bearer {TOKEN}":
            return True
        self._send(401, {"error": "token de servicio ausente o inválido"})
        return False

    def do_GET(self):
        u = urlsplit(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        ruta = u.path.rstrip("/")
        # /health es público (para readiness); el resto exige Bearer.
        if ruta in ("", "/health"):
            return self._send(200, {"status": "ok", "mock": True})
        if not self._autorizado():
            return None
        # INT-01: solvencia de Colecturía.
        if ruta == "/colecturia/solvencia":
            faltan = [p for p in ("identificador", "rol", "tipo_tramite") if not q.get(p)]
            if faltan:
                return self._send(422, {"error": f"faltan parámetros: {', '.join(faltan)}"})
            esc = _escenario("colecturia", q["identificador"])
            if esc == "timeout":
                time.sleep(TIMEOUT_S)
                return self._send(504, {"error": "timeout simulado"})
            rubros = {"deuda_matricula": [{"concepto": "MATRICULA", "monto": 10.00}],
                      "deuda_mensualidad": [{"concepto": "MENSUALIDAD", "monto": 25.00}]}.get(esc, [])
            return self._send(200, {"solvente": not rubros, "rubros": rubros})
        # INT-02: multas de Biblioteca.
        if ruta == "/biblioteca/multas":
            if not q.get("identificador"):
                return self._send(422, {"error": "falta identificador"})
            esc = _escenario("biblioteca", q["identificador"])
            if esc == "timeout":
                time.sleep(TIMEOUT_S)
                return self._send(504, {"error": "timeout simulado"})
            multas = [{"concepto": "MULTA", "monto": 5.00}] if esc == "multa_pendiente" else []
            return self._send(200, {"solvente": not multas, "multas": multas})
        # INT-07: catálogo académico oficial UES.
        cat = _json(CATALOGO, {"facultades": [], "carreras": []})
        if ruta == "/catalogos/facultades":
            return self._send(200, {"items": cat["facultades"]})
        if ruta == "/catalogos/escuelas":       # catálogo oficial: sin nivel escuela
            return self._send(200, {"items": []})
        if ruta == "/catalogos/carreras":
            fac = (q.get("facultad") or "").upper()
            items = [{"codigo": c["codigo"], "nombre": c["nombre"]} for c in cat["carreras"]
                     if not fac or c.get("facultad_codigo", "").upper() == fac]
            if q.get("escuela"):
                items = []
            return self._send(200, {"items": items})
        return self._send(404, {"error": "ruta no definida en el contrato"})

    def do_POST(self):
        ruta = urlsplit(self.path).path.rstrip("/")
        if not self._autorizado():
            return None
        largo = int(self.headers.get("Content-Length") or 0)
        try:
            body = json.loads(self.rfile.read(largo) or b"{}")
        except ValueError:
            return self._send(400, {"error": "JSON inválido"})
        # INT-06: creación de cuenta en Identidad (idempotente por identificador).
        if ruta == "/identidad/cuentas":
            ident = str(body.get("identificador") or "")
            if not ident or not body.get("nombre") or not body.get("rol"):
                return self._send(422, {"error": "identificador, nombre y rol son obligatorios"})
            if ident in CUENTAS:                 # idempotente por clave externa (C-06)
                return self._send(409, {"sub": CUENTAS[ident]["sub"]})
            sub = "mock-" + re.sub(r"[^a-z0-9]", "-", ident.lower())
            CUENTAS[ident] = {"sub": sub, "activa": True}
            return self._send(201, {"sub": sub})
        # INT-06: inactivación de cuenta por sub.
        m = re.fullmatch(r"/identidad/cuentas/([^/]+)/inactivacion", ruta)
        if m:
            sub = unquote(m.group(1))
            for c in CUENTAS.values():
                if c["sub"] == sub:
                    c["activa"] = False
                    return self._send(200, {"sub": sub, "activa": False})
            return self._send(404, {"error": "cuenta no encontrada"})
        return self._send(404, {"error": "ruta no definida en el contrato"})


if __name__ == "__main__":
    puerto = int(os.environ.get("MOCK_PORT", "8099"))
    print(f"mock de sistemas externos en :{puerto}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", puerto), Handler).serve_forever()
