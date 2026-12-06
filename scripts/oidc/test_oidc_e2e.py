"""Prueba E2E del login OIDC contra el Keycloak local.

Simula el navegador: authorize -> formulario Keycloak -> canje en /api/v1/sesion.
Uso: python scripts/oidc/test_oidc_e2e.py [usuario] [clave]
"""
import base64
import hashlib
import http.cookiejar
import json
import os
import re
import ssl
import sys
import urllib.parse
import urllib.request

# IP fija del servidor G2 (ver docs/vpn/PLAN-IP-FIJAS-GRUPO2.md);
# sobreescribible por entorno si la IP cambia.
APP_IP = os.environ.get("APP_IP", "10.77.2.10")
APP_HTTPS_PORT = os.environ.get("APP_HTTPS_PORT", "9443")
KC_PORT = os.environ.get("KC_PORT", "8081")
APP = os.environ.get("APP_BASE", f"https://localhost:{APP_HTTPS_PORT}")
IDP = os.environ.get("IDP_BASE",
                     f"http://{APP_IP}:{KC_PORT}/realms/tpi115/protocol/openid-connect")
REDIRECT = os.environ.get("APP_REDIRECT", f"https://{APP_IP}:{APP_HTTPS_PORT}/")
CLIENT = "carne-pwa"

# Usuario/clave por argv o env (las claves están en secrets/credenciales.md §4).
USER = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("OIDC_TEST_USER", "oidc.estudiante")
PASS = sys.argv[2] if len(sys.argv) > 2 else os.environ.get("OIDC_TEST_PASS", "")
if not PASS:
    sys.exit("Falta la clave: pasala como argv[2] o env OIDC_TEST_PASS "
             "(está en secrets/credenciales.md §4)")

# Certs autofirmados/mkcert del proyecto: no se verifica la cadena TLS.
ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Impide que urllib siga redirects: hay que inspeccionar Location."""
    def redirect_request(self, *a, **k):
        return None


# CookieJar compartida = la misma sesión que tendría el navegador.
cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(
    urllib.request.HTTPCookieProcessor(cj),
    urllib.request.HTTPSHandler(context=ctx),
    NoRedirect,
)


def get(url):
    """GET sin seguir redirects; devuelve (status, body, headers)."""
    try:
        r = opener.open(url, timeout=15)
        return r.status, r.read().decode(), r.headers
    except urllib.error.HTTPError as e:
        return e.code, "", e.headers


def b64url(b: bytes) -> str:
    """Base64url sin padding (formato PKCE/verifier)."""
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


# PKCE S256: verifier aleatorio → challenge = SHA256(verifier).
verifier = b64url(hashlib.sha256(b"e2e" + str(__import__('time').time()).encode()).digest())
challenge = b64url(hashlib.sha256(verifier.encode()).digest())
state = "e2e-state-123"

auth_url = (f"{IDP}/auth?client_id={CLIENT}&redirect_uri={urllib.parse.quote(REDIRECT, safe='')}"
            f"&response_type=code&scope=openid%20profile&code_challenge={challenge}"
            f"&code_challenge_method=S256&state={state}")

# 1) authorize: 200 = formulario login; 302 = ya hay SSO -> code directo
st, html, hdrs = get(auth_url)
loc = hdrs.get("Location", "")
if st == 200:
    m = re.search(r'action="([^"]+)"', html)
    if not m:
        print("FALLO: sin formulario de login"); sys.exit(1)
    action = m.group(1).replace("&amp;", "&")
    req = urllib.request.Request(action, method="POST")
    req.add_header("Content-Type", "application/x-www-form-urlencoded")
    req.data = urllib.parse.urlencode({"username": USER, "password": PASS}).encode()
    try:
        opener.open(req, timeout=15)
        print("FALLO: login sin redirect"); sys.exit(1)
    except urllib.error.HTTPError as e:
        loc = e.headers.get("Location", "")
    print("1) authorize + login Keycloak OK")
elif st in (302, 303):
    print("1) SSO existente -> redirect directo")
else:
    print(f"FALLO authorize: HTTP {st}"); sys.exit(1)

qs = urllib.parse.parse_qs(urllib.parse.urlparse(loc).query)
code = qs.get("code", [None])[0]
ret_state = qs.get("state", [None])[0]
print(f"2) code={'SI' if code else 'NO'} state={'OK' if ret_state == state else ret_state}")
if not code:
    print("Location:", loc[:250]); sys.exit(1)

# 3) canje en el backend (redirect_uri = el mismo del authorize)
body = json.dumps({"code": code, "code_verifier": verifier, "redirect_uri": REDIRECT}).encode()
req = urllib.request.Request(f"{APP}/api/v1/sesion", data=body, method="POST")
req.add_header("Content-Type", "application/json")
try:
    r = opener.open(req, timeout=15)
    data = json.loads(r.read())
    print(f"3) /sesion OK -> {data}")
except urllib.error.HTTPError as e:
    print(f"FALLO canje: HTTP {e.code} {e.read().decode()[:300]}"); sys.exit(1)

# 4) sesion actual con la cookie carne_sesion
st, raw, _ = get(f"{APP}/api/v1/sesion/actual")
print(f"4) /sesion/actual [{st}] -> {raw}")

print("\nE2E OIDC EXITOSO" if st == 200 else "\nFALLO sesion/actual")
