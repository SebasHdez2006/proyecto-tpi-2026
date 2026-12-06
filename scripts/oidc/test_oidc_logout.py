"""Prueba E2E del cierre de sesión OIDC (RP-Initiated Logout).

Simula un navegador completo (misma cookiejar para app + IdP):
  1) login usuario A -> sesion app
  2) POST /sesion/cierre -> devuelve idp_logout_url
  3) navegar esa URL -> Keycloak destruye la sesion SSO y vuelve a la app
  4) authorize de nuevo -> DEBE mostrar el formulario (no re-login silencioso)
  5) login usuario B en la misma sesion -> demuestra que se puede cambiar de usuario

Uso: python scripts/oidc/test_oidc_logout.py [user1] [pass1] [user2] [pass2]
Claves por defecto via env OIDC_TEST_USER/OIDC_TEST_PASS y OIDC_TEST_USER2/OIDC_TEST_PASS2
(valores en secrets/credenciales.md §4).
"""
import base64
import hashlib
import http.cookiejar
import json
import os
import re
import ssl
import sys
import time
import urllib.parse
import urllib.request

# IP fija del servidor G2 (ver docs/vpn/PLAN-IP-FIJAS-GRUPO2.md);
# sobreescribible por entorno si la IP cambia.
APP_IP = os.environ.get("APP_IP", "10.77.2.10")
APP_HTTPS_PORT = os.environ.get("APP_HTTPS_PORT", "9443")
KC_PORT = os.environ.get("KC_PORT", "8081")
APP = os.environ.get("APP_BASE", f"https://{APP_IP}:{APP_HTTPS_PORT}")
IDP = os.environ.get("IDP_BASE",
                     f"http://{APP_IP}:{KC_PORT}/realms/tpi115/protocol/openid-connect")
REDIRECT = os.environ.get("APP_REDIRECT", f"https://{APP_IP}:{APP_HTTPS_PORT}/")
CLIENT = "carne-pwa"

USER1 = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("OIDC_TEST_USER", "oidc.estudiante")
PASS1 = sys.argv[2] if len(sys.argv) > 2 else os.environ.get("OIDC_TEST_PASS", "")
USER2 = sys.argv[3] if len(sys.argv) > 3 else os.environ.get("OIDC_TEST_USER2", "oidc.encargado")
PASS2 = sys.argv[4] if len(sys.argv) > 4 else os.environ.get("OIDC_TEST_PASS2", "")
for name, val in [("PASS1", PASS1), ("PASS2", PASS2)]:
    if not val:
        sys.exit(f"Falta {name}: pasala por argv o env (secrets/credenciales.md §4)")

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


def req(url, data=None, headers=None, method=None):
    """Petición con la cookiejar compartida; devuelve (status, body, headers)."""
    r = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    try:
        resp = opener.open(r, timeout=15)
        return resp.status, resp.read().decode(), resp.headers
    except urllib.error.HTTPError as e:
        return e.code, "", e.headers


def b64url(b: bytes) -> str:
    """Base64url sin padding (formato PKCE/verifier)."""
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def authorize_url():
    """Construye la URL /auth de Keycloak con PKCE S256 y state único."""
    verifier = b64url(hashlib.sha256(b"lo" + str(time.time()).encode()).digest())
    challenge = b64url(hashlib.sha256(verifier.encode()).digest())
    state = f"lo-state-{int(time.time() * 1000)}"
    url = (f"{IDP}/auth?client_id={CLIENT}&redirect_uri={urllib.parse.quote(REDIRECT, safe='')}"
           f"&response_type=code&scope=openid%20profile&code_challenge={challenge}"
           f"&code_challenge_method=S256&state={state}")
    return url, verifier


def login_keycloak(user, pw):
    """Devuelve (code, verifier). 200 = formulario; 302 = SSO ya activo."""
    url, verifier = authorize_url()
    st, html, hdrs = req(url)
    loc = hdrs.get("Location", "")
    if st == 200:
        m = re.search(r'action="([^"]+)"', html)
        if not m:
            print(f"  FALLO: sin formulario de login para {user}"); sys.exit(1)
        action = m.group(1).replace("&amp;", "&")
        data = urllib.parse.urlencode({"username": user, "password": pw}).encode()
        st2, _, hdrs2 = req(action, data=data,
                            headers={"Content-Type": "application/x-www-form-urlencoded"}, method="POST")
        loc = hdrs2.get("Location", "")
        if st2 not in (302, 303):
            print(f"  FALLO: login Keycloak {user} -> HTTP {st2}"); sys.exit(1)
    elif st not in (302, 303):
        print(f"  FALLO authorize {user}: HTTP {st}"); sys.exit(1)
    qs = urllib.parse.parse_qs(urllib.parse.urlparse(loc).query)
    return qs.get("code", [None])[0], verifier


def canjear(code, verifier):
    """Canje del code por sesión en POST /api/v1/sesion (BFF)."""
    body = json.dumps({"code": code, "code_verifier": verifier,
                       "redirect_uri": REDIRECT}).encode()
    st, raw, _ = req(f"{APP}/api/v1/sesion", data=body, method="POST",
                     headers={"Content-Type": "application/json"})
    return st, raw


def sesion_actual():
    """GET /api/v1/sesion/actual con la cookie de sesión."""
    st, raw, _ = req(f"{APP}/api/v1/sesion/actual")
    return st, raw


print("== 1) Login usuario A ==")
code, verifier = login_keycloak(USER1, PASS1)
st, raw = canjear(code, verifier)
print(f"   canje [{st}] {raw[:120]}")
if st not in (200, 201):
    sys.exit(1)
st, raw = sesion_actual()
print(f"   /sesion/actual [{st}] {raw[:120]}")

print("== 2) POST /sesion/cierre ==")
body = json.dumps({"post_logout_redirect_uri": REDIRECT}).encode()
st, raw, _ = req(f"{APP}/api/v1/sesion/cierre", data=body, method="POST",
                 headers={"Content-Type": "application/json"})
print(f"   cierre [{st}] {raw[:200]}")
try:
    logout_url = json.loads(raw)["idp_logout_url"]
except Exception:
    print("   FALLO: respuesta sin idp_logout_url"); sys.exit(1)
if not logout_url or "/logout" not in logout_url:
    print(f"   FALLO: idp_logout_url invalida: {logout_url}"); sys.exit(1)
print(f"   idp_logout_url OK: {logout_url[:110]}...")

print("== 3) Navegar logout del IdP (debe volver a la app) ==")
st, _, hdrs = req(logout_url)
loc = hdrs.get("Location", "")
print(f"   IdP logout -> HTTP {st}, Location: {loc[:90]}")
if st not in (302, 303) or not loc.startswith(REDIRECT.rstrip('/')):
    print("   FALLO: el IdP no redirigio a post_logout_redirect_uri"); sys.exit(1)
st, raw, _ = req(loc)
print(f"   vuelta a la app -> HTTP {st}")

print("== 4) authorize de nuevo: DEBE pedir credenciales (SSO muerto) ==")
url, _ = authorize_url()
st, html, hdrs = req(url)
loc = hdrs.get("Location", "")
if st == 302 or (st == 303):
    print(f"   FALLO: SSO sigue vivo (redirect directo con code) -> {loc[:90]}")
    sys.exit(1)
if st == 200 and 'action="' in html:
    print("   OK: Keycloak muestra el formulario de login (sesion SSO destruida)")
else:
    print(f"   FALLO: respuesta inesperada HTTP {st}"); sys.exit(1)

print("== 5) Login con OTRO usuario en la misma sesion ==")
code, verifier = login_keycloak(USER2, PASS2)
st, raw = canjear(code, verifier)
print(f"   canje {USER2} [{st}] {raw[:120]}")
if st not in (200, 201):
    sys.exit(1)
st, raw = sesion_actual()
print(f"   /sesion/actual [{st}] {raw[:140]}")

print("\nLOGOUT OIDC E2E EXITOSO — se pudo cambiar de usuario tras cerrar sesion")
