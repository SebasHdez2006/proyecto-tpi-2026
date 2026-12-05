"""Aprovisiona el IdP Keycloak local para el carné institucional (una sola vez).

Crea el realm `tpi115`, el cliente OIDC `carne-pwa` y los usuarios de prueba.
Imprime los `sub` (UUID) de cada usuario para insertarlos en `cuentas.sub`.

Uso:  python scripts/keycloak_setup.py
Requiere: Keycloak arriba en http://localhost:8081 (perfil `idp` del compose).
"""
import json
import urllib.parse
import urllib.request
import urllib.error

BASE = "http://localhost:8081"
REALM = "tpi115"
ADMIN_USER = "admin"
ADMIN_PASS = "admin"
CLIENT_ID = "carne-pwa"
CLIENT_SECRET = "***REMOVED***"  # dev local; el del campus lo da el docente

REDIRECT_URIS = [
    "https://10.77.2.100:9443/*",
    "https://10.77.2.100.nip.io:9443/*",
    "https://registro-g2.duckdns.org:9443/*",
    "https://localhost:9443/*",
    "http://localhost:5173/*",   # vite dev
]

USUARIOS = [
    {"username": "oidc.estudiante", "password": "***REMOVED***", "firstName": "Estudiante", "lastName": "OIDC"},
    {"username": "oidc.encargado", "password": "***REMOVED***", "firstName": "Encargado", "lastName": "OIDC"},
    {"username": "oidc.admin", "password": "***REMOVED***", "firstName": "Admin", "lastName": "OIDC"},
]


def req(method, url, token=None, body=None, form=False):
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
        "attributes": {"pkce.code.challenge.method": "S256"},
    })
    print(f"cliente: {st} {res if st not in (200, 201, 409) else ''}")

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

    print("\n=== RESUMEN ===")
    print(f"client_secret: {CLIENT_SECRET}")
    for k, v in subs.items():
        print(f"{k} -> sub={v}")


if __name__ == "__main__":
    main()
