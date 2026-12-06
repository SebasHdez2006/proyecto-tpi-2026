"""Aprovisiona el IdP Keycloak local para el carné institucional (una sola vez).

Crea el realm `tpi115`, el cliente OIDC `carne-pwa` y los usuarios de prueba.
Imprime los `sub` (UUID) de cada usuario para insertarlos en `cuentas.sub`.

Uso:  python scripts/oidc/keycloak_setup.py
Requiere: Keycloak arriba en http://localhost:8081 (perfil `idp` del compose).

Credenciales por variables de entorno (NUNCA hardcodear — ver
secrets/credenciales.md §4/§8). Si no se definen, se generan aleatorias y se
imprimen al final para guardarlas en secrets/credenciales.md:
  KC_ADMIN_USER / KC_ADMIN_PASSWORD   (admin bootstrap de Keycloak)
  OIDC_CLIENT_SECRET                  (client_secret del cliente carne-pwa)
  OIDC_PASS_ESTUDIANTE / _ENCARGADO / _ADMIN   (claves de los usuarios)
"""
import json
import os
import secrets as _secrets
import urllib.request
import urllib.error

BASE = "http://localhost:8081"
REALM = "tpi115"


def _env_file_value(key):
    """Lee una clave de deploy/.env (gitignored) como fallback de os.environ.

    deploy/.env guarda el KC_ADMIN_PASSWORD real que usa el compose para el
    bootstrap — sin él la consola /admin queda con admin/admin."""
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "..", "..", "deploy", ".env")
    try:
        with open(env_path, encoding="utf-8-sig") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, _, v = line.partition("=")
                if k.strip() == key:
                    return v.strip().strip('"').strip("'")
    except OSError:
        pass
    return None


ADMIN_USER = (os.environ.get("KC_ADMIN_USER")
              or _env_file_value("KC_ADMIN") or "admin")
ADMIN_PASS = (os.environ.get("KC_ADMIN_PASSWORD")
              or _env_file_value("KC_ADMIN_PASSWORD") or "admin")
CLIENT_ID = "carne-pwa"
CLIENT_SECRET = os.environ.get("OIDC_CLIENT_SECRET") or _secrets.token_urlsafe(24)

# Redirect URIs del client carne-pwa. La IP/dominio de la app se pueden
# sobreescribir por entorno (el launcher las actualiza en caliente vía Admin
# API); los defaults son la IP fija del servidor G2 (ver
# docs/vpn/PLAN-IP-FIJAS-GRUPO2.md).
APP_IP = os.environ.get("APP_IP", "10.77.2.10")
APP_DOMAIN = os.environ.get("APP_DOMAIN", "")          # vacío = {APP_IP}.nip.io
APP_HTTPS_PORT = os.environ.get("APP_HTTPS_PORT", "9443")
_HOSTS = [APP_IP, APP_DOMAIN or f"{APP_IP}.nip.io", "localhost"]
REDIRECT_URIS = [f"https://{h}:{APP_HTTPS_PORT}/*" for h in _HOSTS] + [
    "https://registro-g2.duckdns.org:9443/*",
    "http://localhost:5173/*",   # vite dev
]

# Usuarios de prueba: una clave por rol para el flujo BFF.
USUARIOS = [
    {"username": "oidc.estudiante", "password": os.environ.get("OIDC_PASS_ESTUDIANTE") or _secrets.token_urlsafe(12), "firstName": "Estudiante", "lastName": "OIDC"},
    {"username": "oidc.encargado", "password": os.environ.get("OIDC_PASS_ENCARGADO") or _secrets.token_urlsafe(12), "firstName": "Encargado", "lastName": "OIDC"},
    {"username": "oidc.admin", "password": os.environ.get("OIDC_PASS_ADMIN") or _secrets.token_urlsafe(12), "firstName": "Admin", "lastName": "OIDC"},
]


def req(method, url, token=None, body=None, form=False):
    """Petición HTTP mínima (JSON o form-urlencoded). Devuelve (status, body)."""
    if form:
        data = urllib.parse.urlencode(body).encode()
    else:
        data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(url, data=data, method=method)
    r.add_header("Content-Type", "application/x-www-form-urlencoded" if form else "application/json")
    if token:
        r.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(r, timeout=15) as resp:
            raw = resp.read()
            return resp.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:400]


def main():
    """Secuencia de aprovisionamiento: token admin → realm → cliente → usuarios."""
    # 1) Token de admin (realm master, cliente admin-cli)
    st, tok = req("POST", f"{BASE}/realms/master/protocol/openid-connect/token",
                  body={"grant_type": "password", "client_id": "admin-cli",
                        "username": ADMIN_USER, "password": ADMIN_PASS}, form=True)
    tok = tok["access_token"] if isinstance(tok, dict) else tok
    print("admin token OK")

    # 2) Realm tpi115 (idempotente: 409 = ya existe)
    st, res = req("POST", f"{BASE}/admin/realms", token=tok,
                  body={"realm": REALM, "enabled": True, "displayName": "TPI115 Carné"})
    print(f"realm: {st} {res if st not in (200, 201, 409) else ''}")

    # 3) Cliente carne-pwa (confidencial, standard flow + PKCE S256)
    st, res = req("POST", f"{BASE}/admin/realms/{REALM}/clients", token=tok, body={
        "clientId": CLIENT_ID, "enabled": True, "protocol": "openid-connect",
        "publicClient": False, "secret": CLIENT_SECRET,
        "standardFlowEnabled": True, "implicitFlowEnabled": False,
        "directAccessGrantsEnabled": False, "serviceAccountsEnabled": False,
        "redirectUris": REDIRECT_URIS, "webOrigins": [],
        "attributes": {"pkce.code.challenge.method": "S256",
                       # Keycloak separa valores multivalor de atributos con "##"
                       "post.logout.redirect.uris": "##".join(REDIRECT_URIS)},
    })
    print(f"cliente: {st} {res if st not in (200, 201, 409) else ''}")

    # 3b) Si ya existía (409), asegurar redirect/post-logout URIs sin tocar el secret
    st, clients = req("GET", f"{BASE}/admin/realms/{REALM}/clients?clientId={CLIENT_ID}", token=tok)
    if isinstance(clients, list) and clients:
        c = clients[0]
        c["redirectUris"] = REDIRECT_URIS
        c.setdefault("attributes", {})["post.logout.redirect.uris"] = "##".join(REDIRECT_URIS)
        c["attributes"]["pkce.code.challenge.method"] = "S256"
        st, res = req("PUT", f"{BASE}/admin/realms/{REALM}/clients/{c['id']}", token=tok, body=c)
        print(f"cliente update: {st}")

    # 4) Usuarios de prueba
    subs = {}
    for u in USUARIOS:
        st, res = req("POST", f"{BASE}/admin/realms/{REALM}/users", token=tok, body={
            "username": u["username"], "enabled": True, "emailVerified": True,
            "firstName": u["firstName"], "lastName": u["lastName"],
            "credentials": [{"type": "password", "value": u["password"], "temporary": False}],
        })
        # El id (sub) se obtiene buscando por username
        st2, users = req("GET", f"{BASE}/admin/realms/{REALM}/users?username={u['username']}&exact=true", token=tok)
        uid = users[0]["id"] if isinstance(users, list) and users else "?"
        subs[u["username"]] = uid
        print(f"usuario {u['username']}: create={st} sub={uid}")

    print("\n=== RESUMEN (guardar en secrets/credenciales.md §4/§8) ===")
    print(f"AUTH_CLIENT_SECRET={CLIENT_SECRET}")
    for k, v in subs.items():
        pw = next(u["password"] for u in USUARIOS if u["username"] == k)
        print(f"{k} -> sub={v}  clave={pw}")


if __name__ == "__main__":
    main()
