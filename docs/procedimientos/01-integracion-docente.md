# Procedimiento 01 — Integración cuando el docente entregue los recursos

> Caso: el docente respondió la solicitud y entregó **dominio DNS +
> credenciales Technitium + certificado TLS + cliente OIDC + usuarios de
> prueba**. Este manual los activa en orden. **Tiempo estimado: 1–2 horas**
> (la mayoría es configuración, no código).
>
> Lo que pedimos está en el mensaje enviado — los nombres esperados:
> dominio `registro-g2.campus.dpdns.org`, client OIDC `registro-g2`, realm
> `campus` de Keycloak.
>
> **Versión ejecutable**: la lista de tareas marca-una-a-una con comandos y
> verificaciones está en
> [`13-checklist-credenciales-docente.md`](13-checklist-credenciales-docente.md).
>
> **✅ ESTADO (actualizado): la sección 4 (cambios de código) YA ESTÁ HECHA** —
> PKCE + state en el frontend, `redirect_uri` dinámico en `/sesion`, ARGs
> `VITE_IDP_*` en el build. Cuando llegue el `client_id`/`secret` del campus
> **solo hay que cambiar valores en `deploy/env/.env` y `deploy/.env` + rebuild**;
> el código no se toca. Mientras tanto el IdP local Keycloak ya da login OIDC
> real (ver procedimiento 02, ya ejecutado).

## 0. Qué vas a recibir (checklist de entrada)

Marca cada pieza conforme llegue:

- [ ] **Dominio** confirmado (ej. `registro-g2.campus.dpdns.org`)
- [ ] **Credenciales Technitium** (usuario/clave del panel `:5380`) **o**
      el registro DNS ya creado
- [ ] **Certificado TLS**: `server.crt` (o `.pem`) + `server.key` para ese
      dominio — emitido por la CA del ecosistema
- [ ] **Cliente OIDC**: `client_id` (esperado `registro-g2`), `client_secret`
- [ ] **Usuarios de prueba**: ≥2 cuentas con su `sub` de Keycloak
- [ ] **Confirmación** de si `10.77.2.100` es estable (si no, hay paso extra)

Si falta alguna pieza, salta al procedimiento parcial correspondiente
(§8).

Destino de cada pieza entregada:

```mermaid
flowchart LR
    subgraph entrega["Lo que entrega el docente"]
        DOM["Dominio DNS<br/>registro-g2.campus.dpdns.org"]
        TEC["Credenciales<br/>Technitium :5380"]
        TLS["Certificado TLS<br/>server.crt + server.key"]
        OIDC["client_id + secret<br/>client 'registro-g2'"]
        USR["Usuarios de prueba<br/>(≥2 cuentas)"]
    end
    DOM --> R1["Registro A → 10.77.2.100"]
    TEC --> R1
    TLS --> R2["deploy/certs/ → nginx"]
    OIDC --> R3["deploy/env/.env AUTH_CLIENT_*<br/>+ rebuild con VITE_IDP_*"]
    USR --> R4["pruebas de login<br/>realm campus"]
    R1 --> APP["App en :9443"]
    R2 --> APP
    R3 --> APP
```

## 1. DNS — crear el registro A

**Objetivo**: `registro-g2.campus.dpdns.org` → `10.77.2.100`.

### Opción A — Panel web (si te dieron usuario/clave)

1. Con la VPN conectada, abrir `http://dns.campus.dpdns.org:5380`.
2. Login con el usuario DNS entregado.
3. Ir a la zona `campus.dpdns.org` → **Add Record**:
   - Type: `A`
   - Name: `registro-g2` (o el FQDN completo si lo pide)
   - Value/IP: `10.77.2.100`
   - TTL: default
4. Guardar.

### Opción B — API de Technitium (si te dieron API token)

```sh
# Technitium API: POST /api/user/login o con token en header
# Crear registro A (ajusta zona/nombre según lo entregado):
curl -X POST "http://dns.campus.dpdns.org:5380/api/zones/records/add" \
  -H "Authorization: Bearer <API_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"zone":"campus.dpdns.org","domain":"registro-g2","type":1,"ipAddress":"10.77.2.100","ttl":3600}'
```

> El `type:1` es A en Technitium. Si el panel no te deja crear en la zona
> `campus.dpdns.org` completa, puede que te hayan dado una **zona propia**
> (ej. `g2.campus.dpdns.org`) — entonces el registro va dentro de esa zona.

### Verificar

```sh
nslookup registro-g2.campus.dpdns.org
# Debe responder 10.77.2.100 (el DNS de la VPN lo resuelve)
```

## 2. Certificado TLS — instalar

**Objetivo**: nginx usa el cert real en vez del autofirmado.

1. Copiar los archivos entregados a `deploy/certs/`:
   ```
   deploy/certs/server.crt   ← el certificado (o .pem)
   deploy/certs/server.key   ← la llave privada
   ```
   > Si el cert viene como `.pem` único con cert+key, separarlos o pedir
   > los dos archivos. La llave **nunca** se commitea (gitignored).
2. Verificar que el cert cubre el dominio:
   ```sh
   openssl x509 -in deploy/certs/server.crt -noout -subject -ext subjectAltName
   # Debe incluir DNS:registro-g2.campus.dpdns.org (o *.campus.dpdns.org)
   ```
3. Reiniciar solo nginx para que tome el cert:
   ```sh
   cd deploy
   docker compose restart nginx
   ```
4. Verificar:
   ```sh
   curl -v https://registro-g2.campus.dpdns.org:9443/api/v1/health
   # Ya NO debe aparecer "self-signed" — certificado válido
   ```

> **Nota**: nginx lee `/etc/nginx/certs/server.crt|key` (montado desde
> `deploy/certs/`). Si el archivo tiene otro nombre, renombrarlo a
> `server.crt`/`server.key`. El entrypoint **solo genera autofirmado si los
> archivos NO existen** — al existir los reales, los usa tal cual.

## 3. Cliente OIDC — configuración en Keycloak

El docente pudo crearlo por ti, o puedes crearlo tú si te dieron acceso de
admin al realm `campus` (`https://idp.campus.dpdns.org:8443/admin/master/console/`):

1. **Clients → Create client**:
   - Client ID: `registro-g2` (o el entregado)
   - Client authentication: **ON** (confidential — el canje lo hace el backend)
   - Standard flow: **ON**
   - Valid redirect URIs:
     - `https://registro-g2.campus.dpdns.org/`
     - `https://registro-g2.campus.dpdns.org:9443/`
     - `https://10.77.2.100:9443/` (acceso directo por IP)
2. Copiar el **client_secret** de la pestaña Credentials.
3. Anotar el `aud` por defecto del access token (suele ser `account`).

## 4. Cambios de código (los 3 pendientes)

Estos son los ajustes que el sistema necesita para el OIDC real — **sin
ellos el login institucional falla**. Son pequeños y quirúrgicos.

### 4.1 Backend — `AUTH_REDIRECT_URI` en el canje

Keycloak **exige** `redirect_uri` en el POST a `/token` cuando va en el
authorize. Actualmente `sesion.py` no lo envía.

**a) `backend/app/core/config.py`** — agregar la variable:
```python
auth_redirect_uri: str = ""             # redirect_uri del flujo OIDC (Keycloak lo exige)
```
(junto a las otras `auth_*`, ~línea 37)

**b) `backend/app/api/v1/routers/sesion.py`** — en `_canjear_en_idp`, agregar
`redirect_uri` al POST de token (~línea 46-49):
```python
r = await cli.post(f"{settings.identidad_api_url}/token",
                   data={"grant_type": "authorization_code", "code": code,
                         "code_verifier": verifier, "client_id": settings.auth_client_id,
                         "client_secret": settings.auth_client_secret,
                         "redirect_uri": settings.auth_redirect_uri})
```

### 4.2 Frontend — PKCE completo

El `Login` actual arma la URL con `code_challenge_method=S256` pero **no
genera ni envía `code_challenge`**, y `pkce_verifier` se lee de
sessionStorage sin que nadie lo escriba. Hay que implementarlo:

**a) `frontend/src/App.jsx`** — en el componente `Login` (o un helper):
```js
// Generar verifier (43-128 chars urlsafe) y challenge S256
const b64url = (buf) => btoa(String.fromCharCode(...new Uint8Array(buf)))
  .replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'')
async function pkce() {
  const verifier = b64url(crypto.getRandomValues(new Uint8Array(32)))
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(verifier))
  return { verifier, challenge: b64url(digest) }
}
// Al hacer click en "Ingresar con la cuenta institucional":
//   const {verifier, challenge} = await pkce()
//   sessionStorage.setItem('pkce_verifier', verifier)
//   sessionStorage.setItem('oauth_state', state)   // state aleatorio anti-CSRF
//   href = `${IDP_AUTH}?client_id=...&redirect_uri=...&response_type=code
//          &scope=openid profile&code_challenge=${challenge}
//          &code_challenge_method=S256&state=${state}`
```
- Agregar `state` aleatorio y **validarlo** al volver (`?state=` debe coincidir
  con el guardado — anti-CSRF).
- En el boot (~línea 1550), donde hoy se lee `?code=`, también leer `?state=`
  y verificarlo antes de llamar `api.crearSesion(code, verifier)`.

**b) Build args** — `deploy/nginx/Dockerfile`: agregar los ARG para que el
build reciba las URLs del IdP:
```dockerfile
ARG VITE_IDP_AUTHORIZE_URL=
ARG VITE_IDP_CLIENT_ID=
ARG VITE_IDP_REDIRECT_URI=
ENV VITE_IDP_AUTHORIZE_URL=$VITE_IDP_AUTHORIZE_URL \
    VITE_IDP_CLIENT_ID=$VITE_IDP_CLIENT_ID \
    VITE_IDP_REDIRECT_URI=$VITE_IDP_REDIRECT_URI
```
(y pasarlos como `build.args` en `docker-compose.yml` bajo `nginx.build`)

### 4.3 `cuentas` — mapear los `sub` de Keycloak

Los usuarios de prueba del IdP tienen un `sub` (UUID) que debe existir en
nuestra tabla `cuentas` para que el login los reconozca:

```sql
-- Como migrador (tpi115). Reemplazar <sub> por el ID real de cada usuario.
-- titular_id apunta al titular del seed que representa a esa persona.
INSERT INTO cuentas (sub, titular_id, rol, activa) VALUES
  ('<SUB_KEYCLOAK_USER1>', <id_titular>, 'ESTUDIANTE', true),
  ('<SUB_KEYCLOAK_USER2>', <id_titular>, 'ENCARGADO', true)
ON CONFLICT (sub) DO NOTHING;
```

> Si el docente solo dio usuarios sin `sub`, obtenerlo del token: hacer login
> y decodificar el JWT (el `sub` está en el payload), o consultarlo en
> Keycloak admin → Users → ID.

## 5. Variables de entorno — `deploy/env/.env`

Actualizar las de identidad (los `AUTH_*`/`IDENTIDAD_*` hoy están vacíos/dev):

```ini
APP_FQDN=registro-g2.campus.dpdns.org
CORS_ALLOWED_ORIGINS=https://registro-g2.campus.dpdns.org,https://10.77.2.100:9443

# Identidad OIDC real
IDENTIDAD_API_URL=https://idp.campus.dpdns.org:8443/realms/campus/protocol/openid-connect
AUTH_ISSUER=https://idp.campus.dpdns.org:8443/realms/campus
AUTH_JWKS_URL=https://idp.campus.dpdns.org:8443/realms/campus/protocol/openid-connect/certs
AUTH_AUDIENCE=account
AUTH_CLIENT_ID=registro-g2
AUTH_CLIENT_SECRET=<secreto entregado>
AUTH_REDIRECT_URI=https://registro-g2.campus.dpdns.org/    # o :9443/ según redirect registrado
```

Y en `deploy/.env` (compose):
```ini
DOMAIN=registro-g2.campus.dpdns.org
# HTTPS_PORT=443 si liberaste el 443 (vpnserver detenido); si no, déjalo en 9443
```

> **IMPORTANTE sobre el puerto**: las redirect URIs del client OIDC deben
> coincidir **exactamente** con la URL final. Si la app queda en `:9443`,
> `AUTH_REDIRECT_URI` y `VITE_IDP_REDIRECT_URI` deben llevar `:9443`. Si
> liberas el 443, usa la URL limpia. **Decide el puerto ANTES de configurar
> los redirect URIs** — deben ser idénticos en Keycloak, `.env` y el frontend.

## 6. Build args del frontend — `deploy/docker-compose.yml`

En el servicio `nginx`, pasar los ARG del IdP al build (junto a los
`VITE_API_BASE` existentes):

```yaml
nginx:
  build:
    context: ..
    dockerfile: deploy/nginx/Dockerfile
    args:
      VITE_API_BASE: /api/v1
      VITE_IDP_AUTHORIZE_URL: https://idp.campus.dpdns.org:8443/realms/campus/protocol/openid-connect/auth
      VITE_IDP_CLIENT_ID: registro-g2
      VITE_IDP_REDIRECT_URI: https://registro-g2.campus.dpdns.org/   # según puerto elegido
```

## 7. Rebuild y verificación

```sh
cd deploy
docker compose up -d --build        # reconstruye nginx (frontend) + apps
docker compose ps                   # todo healthy
```

Verificación completa:

```sh
# 1. DNS + cert
curl -v https://registro-g2.campus.dpdns.org:9443/api/v1/health   # cert VÁLIDO, no self-signed

# 2. Discovery del IdP (opcional)
curl -s https://idp.campus.dpdns.org:8443/realms/campus/.well-known/openid-configuration | head

# 3. Login real: abrir https://registro-g2.campus.dpdns.org:9443
#    → "Ingresar con la cuenta institucional" → Keycloak → vuelve con ?code=
#    → POST /sesion canjea en Keycloak → cookies → app adentro

# 4. Las APIs de servicio siguen igual (STUB se mantiene para Colecturía/Bib)
```

## 8. Si falta alguna pieza (integración parcial)

| Pieza que falta | Qué puedes hacer |
|---|---|
| Solo DNS, sin cert | Dominio resuelve pero cert sigue autofirmado → la URL bonita funciona con advertencia |
| DNS + cert, sin OIDC | URL limpia con candado válido + login STUB → gran mejora para la defensa |
| OIDC, sin DNS/cert | Login real pero URL sigue `10.77.2.100:9443` — depende del orden |
| Solo usuarios de prueba | Útil solo junto con el client OIDC |

**Prioridad si el docente da algo parcial**: cert+DNS primero (elimina la
advertencia, más visible en la defensa), luego OIDC.

## 9. Después de integrar — checklist final

- [ ] `nslookup registro-g2.campus.dpdns.org` → `10.77.2.100`
- [ ] `curl -v https://registro-g2.campus.dpdns.org:9443/...` → cert válido
- [ ] Login con cuenta institucional real funciona de punta a punta
- [ ] `cuentas` tiene los `sub` de los usuarios de prueba
- [ ] Las 3 redirect URIs registradas coinciden con la URL real
- [ ] La app sigue accesible por `https://10.77.2.100:9443` (fallback)
- [ ] Otros grupos pueden entrar por el dominio nuevo
- [ ] Actualizar `docs/vpn/DESPLIEGUE-VPN.md` con el estado final
