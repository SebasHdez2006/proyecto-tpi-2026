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
> **Cambio de lo entregado (dic-2026)**: el docente no creó subdominio
> propio — asignó la ruta compartida `registro.campus.dpdns.org:8443`
> (proxy del ecosistema → nosotros). El client OIDC del realm `campus`
> puede llamarse distinto (p.ej. `registro-web` ya existe para la app de
> referencia del docente — hay que pedir uno propio, sugerido
> `registro-g2` o `carnet-ues`).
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
>
> **✅ ACTUALIZACIÓN dic-2026 — dominio/cert YA RESUELTOS (distinto a lo
> pedido)**: el docente asignó la **ruta compartida del ecosistema**
> `https://registro.campus.dpdns.org:8443/` — el proxy reverso
> (`10.77.0.3`, Caddy) termina el TLS `*.campus.dpdns.org` y reenvía a
> `10.77.2.10:9443`. Verificado e2e con `APP_ENV_MODE=INTERNET`+`PRUEBAS`.
> **Este procedimiento queda reducido a**: cliente OIDC en realm `campus`
> (§3, §5 parcial, §7–§9). Las secciones §1–§2 (DNS propio + cert propio)
> **ya no aplican** — el proxy las cubre. Ojo: `registro.campus.dpdns.org`
> es NUESTRA app (grupo 2 = "registro"/carné), no una referencia.

## 0. Qué vas a recibir (checklist de entrada)

Marca cada pieza conforme llegue:

- [ ] **Dominio** confirmado (ej. `registro-g2.campus.dpdns.org`)
- [ ] **Credenciales Technitium** (usuario/clave del panel `:5380`) **o**
      el registro DNS ya creado
- [ ] **Certificado TLS**: `server.crt` (o `.pem`) + `server.key` para ese
      dominio — emitido por la CA del ecosistema
- [ ] **Cliente OIDC**: `client_id` (esperado `registro-g2`), `client_secret`
- [ ] **Usuarios de prueba**: ≥2 cuentas con su `sub` de Keycloak
- [ ] **Confirmación** de si `10.77.2.10` es estable (si no, hay paso extra)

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
    DOM --> R1["Registro A → 10.77.2.10"]
    TEC --> R1
    TLS --> R2["deploy/certs/ → nginx"]
    OIDC --> R3["deploy/env/.env AUTH_CLIENT_*<br/>+ rebuild con VITE_IDP_*"]
    USR --> R4["pruebas de login<br/>realm campus"]
    R1 --> APP["App en :9443"]
    R2 --> APP
    R3 --> APP
```

## 1. DNS — crear el registro A — ⛔ NO APLICA (resuelto por el proxy)

> La ruta `registro.campus.dpdns.org:8443` ya está asignada y resuelve al
> proxy `10.77.0.3` → nosotros. Esta sección queda como referencia por si
> algún día se pidiera un subdominio propio. Lo que sigue usa el nombre
> hipotético `registro-g2.campus.dpdns.org`.

**Objetivo**: `registro-g2.campus.dpdns.org` → `10.77.2.10`.

### Opción A — Panel web (si te dieron usuario/clave)

1. Con la VPN conectada, abrir `http://dns.campus.dpdns.org:5380`.
2. Login con el usuario DNS entregado.
3. Ir a la zona `campus.dpdns.org` → **Add Record**:
   - Type: `A`
   - Name: `registro-g2` (o el FQDN completo si lo pide)
   - Value/IP: `10.77.2.10`
   - TTL: default
4. Guardar.

### Opción B — API de Technitium (si te dieron API token)

```sh
# Technitium API: POST /api/user/login o con token en header
# Crear registro A (ajusta zona/nombre según lo entregado):
curl -X POST "http://dns.campus.dpdns.org:5380/api/zones/records/add" \
  -H "Authorization: Bearer <API_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"zone":"campus.dpdns.org","domain":"registro-g2","type":1,"ipAddress":"10.77.2.10","ttl":3600}'
```

> El `type:1` es A en Technitium. Si el panel no te deja crear en la zona
> `campus.dpdns.org` completa, puede que te hayan dado una **zona propia**
> (ej. `g2.campus.dpdns.org`) — entonces el registro va dentro de esa zona.

### Verificar

```sh
nslookup registro-g2.campus.dpdns.org
# Debe responder 10.77.2.10 (el DNS de la VPN lo resuelve)
```

## 2. Certificado TLS — instalar — ⛔ NO APLICA (lo termina el proxy)

> El TLS `*.campus.dpdns.org` lo termina el proxy reverso del ecosistema;
> no necesitamos cert propio para la URL oficial (el interno de
> `deploy/certs/` solo sirve al fallback directo `:9443`). Referencia.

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
   - Valid redirect URIs (con la ruta compartida asignada):
     - `https://registro.campus.dpdns.org:8443/*`
     - `https://registro.campus.dpdns.org/*` (por si el proxy migra al 443)
     - `https://10.77.2.10:9443/*` (acceso directo por IP, fallback)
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

> **Con la ruta compartida ya asignada** el FQDN es `registro.campus.dpdns.org:8443`
> (el TLS lo termina el proxy — nuestro nginx sigue en `:9443` interno con
> su cert interno, que solo se usa por el fallback directo). Valores ya
> aplicados en `.env` (dic-2026); lo que falta es el client del realm `campus`:

```ini
APP_FQDN=registro.campus.dpdns.org
CORS_ALLOWED_ORIGINS=https://registro.campus.dpdns.org:8443,https://10.77.2.10:9443

# Identidad OIDC real (pendiente: client propio en realm `campus`)
IDENTIDAD_API_URL=https://idp.campus.dpdns.org:8443/realms/campus/protocol/openid-connect
AUTH_ISSUER=https://idp.campus.dpdns.org:8443/realms/campus
AUTH_JWKS_URL=https://idp.campus.dpdns.org:8443/realms/campus/protocol/openid-connect/certs
AUTH_AUDIENCE=account
AUTH_CLIENT_ID=<client_id campus>          # pendiente del docente
AUTH_CLIENT_SECRET=<secreto campus>        # pendiente del docente
AUTH_REDIRECT_URI=https://registro.campus.dpdns.org:8443/
```

> **IMPORTANTE sobre el puerto**: el proxy escucha en **`:8443`** → la
> redirect URI oficial lleva `:8443` (ya registrada en el client local
> `carne-pwa`). Las redirect URIs del client OIDC deben coincidir
> **exactamente** con la URL final — `:8443` en Keycloak, `AUTH_REDIRECT_URI`
> y el frontend.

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
      VITE_IDP_CLIENT_ID: <client_id campus>
      VITE_IDP_REDIRECT_URI: https://registro.campus.dpdns.org:8443/
```

## 7. Rebuild y verificación

```sh
cd deploy
docker compose up -d --build        # reconstruye nginx (frontend) + apps
docker compose ps                   # todo healthy
```

Verificación completa:

```sh
# 1. DNS + cert (ya verificado dic-2026)
curl -v https://registro.campus.dpdns.org:8443/api/v1/health   # cert VÁLIDO *.campus.dpdns.org

# 2. Discovery del IdP
curl -s https://idp.campus.dpdns.org:8443/realms/campus/.well-known/openid-configuration | head

# 3. Login real: abrir https://registro.campus.dpdns.org:8443
#    → "Ingresar con la cuenta institucional" → Keycloak campus → ?code=
#    → POST /sesion canjea en Keycloak → cookies → app adentro

# 4. Las APIs de servicio siguen igual (STUB se mantiene para Colecturía/Proceso)
```

## 8. Si falta alguna pieza (integración parcial)

| Pieza que falta | Qué puedes hacer |
|---|---|
| ~~DNS/cert~~ ya resueltos (proxy) | ✅ Hecho — `registro.campus.dpdns.org:8443` con cert válido |
| Solo OIDC (sin client campus) | Login real vía Keycloak local `tpi115` + URL oficial limpia → estado actual |
| OIDC campus sin usuarios `sub` | Pedir los `sub` y actualizar `cuentas` (como se hizo con los 3 del local) |
| Solo usuarios de prueba | Útil solo junto con el client OIDC |

## 9. Después de integrar — checklist final

- [x] DNS + cert: `registro.campus.dpdns.org:8443` → proxy `10.77.0.3` → `10.77.2.10:9443`, wildcard válido
- [x] Login OIDC real funciona de punta a punta (Keycloak local `tpi115`, usuarios `oidc.*`, verificado dic-2026)
- [x] `cuentas` tiene los `sub` de los usuarios de prueba locales
- [ ] Client OIDC propio en realm `campus` + sus `sub` → migrar `IDENTIDAD_API_URL`/`AUTH_*`/`VITE_IDP_*`
- [ ] Redirect URIs del client campus registradas (`https://registro.campus.dpdns.org:8443/*`)
- [x] La app sigue accesible por `https://10.77.2.10:9443` (fallback directo)
- [ ] Otros grupos pueden entrar por el dominio oficial (verificar inter-grupos)
- [x] `docs/vpn/DESPLIEGUE-VPN.md` y `manuales/conexiones.md` actualizados con la URL oficial
