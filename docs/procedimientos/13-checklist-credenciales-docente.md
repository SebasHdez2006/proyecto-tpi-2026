# Procedimiento 13 — Checklist post-credenciales del docente

> **⏩ ESTADO (11-dic-2026) — checklist ejecutado para Campus**:
> - ✅ **DNS + cert**: resueltos por el proxy del ecosistema — la ruta
>   asignada es `https://registro.campus.dpdns.org:8443` (NO
>   `registro-g2.*`). Las secciones **§1 y §2 ya no aplican**.
> - ✅ **Modo**: `APP_ENV_MODE=INTERNET` + `APP_ENTORNO=PRUEBAS` activos;
>   cookies Secure y balanceo por el proxy.
> - ✅ **Recibido de Grupo 1/3**: cliente OIDC Campus, configuración de INT-07,
>   CA y vínculos privados de cuentas. La configuración está integrada y las
>   cuatro cuentas activas están vinculadas por `issuer + sub`.
> - ✅ **Despliegue**: app1/app2/app3/nginx reconstruidos y recreados; la
>   sesión distribuida usa Redis central.
> - ⏳ **Mantenimiento**: renovar la CA antes del 22-dic-2026 y ejecutar la
>   prueba interactiva desde un navegador que confíe en ella.
> - ℹ️ El Keycloak local queda como respaldo INTRANET; no es el proveedor del
>   login oficial.
>
> **Qué es**: la lista de tareas marca-una-a-una para activar los recursos
> que entregue el docente (dominio DNS, certificado TLS, cliente OIDC,
> usuarios de prueba). El **porqué** de cada paso está en
> [`01-integracion-docente.md`](01-integracion-docente.md); aquí solo está
> el **qué hacer, en orden, con su verificación**.
>
> **Dónde**: todo se ejecuta en el equipo del coordinador (`10.77.2.10`)
> con la VPN conectada y Docker Desktop encendido. `cd deploy` salvo que
> se indique otra ruta.
>
> **Tiempo estimado**: 1.5–2 h (la mayoría es configuración + verificaciones).

## Piezas esperadas (resumen)

| # | Pieza | Valor esperado |
|---|-------|----------------|
| 1 | Dominio | ✅ Ya no `registro-g2.*` — ruta asignada `registro.campus.dpdns.org:8443` (proxy del ecosistema) |
| 2 | DNS | ✅ Resuelto por el proxy (`10.77.0.3`) — no requiere registro propio |
| 3 | TLS | ✅ Wildcard `*.campus.dpdns.org` lo termina el proxy — `deploy/certs/` sigue interno |
| 4 | OIDC | ✅ Cliente Campus configurado en `https://10.77.1.10:8444/oidc`; secretos en configuración privada |
| 5 | Usuarios | ✅ Cuatro cuentas activas vinculadas por `issuer + sub`; valores privados |
| 6 | IP VPN | ✅ `10.77.2.10` fija (esquema docente dic-2026) |

Si falta una pieza → ver §11 (integración parcial). Si falta todo →
[`02-plan-b-sin-docente.md`](02-plan-b-sin-docente.md).

---

## 0. Precondiciones y respaldo

- [ ] VPN SoftEther conectada al hub `HUB_GRUPO2`
- [ ] `ipconfig | findstr "10.77"` muestra `10.77.2.10`
- [ ] `docker compose -f deploy/docker-compose.yml ps` → 6 contenedores `Up`
- [ ] `curl -s https://registro.campus.dpdns.org:8443/api/v1/health` → `{"status":"ok"}` (oficial) · `curl -k https://10.77.2.10:9443/api/v1/health` → fallback directo
- [ ] Respaldo de la config actual (por si hay que volver atrás):
  ```sh
  cp deploy/env/.env deploy/env/.env.pre-credenciales.bak
  cp deploy/.env deploy/.env.pre-credenciales.bak
  cp deploy/certs/server.crt deploy/certs/server.crt.autofirmado.bak 2>/dev/null
  cp deploy/certs/server.key deploy/certs/server.key.autofirmado.bak 2>/dev/null
  ```
- [ ] `git status` limpio o cambios commiteados (el `.env` real nunca se commitea)

## 1. DNS — registro A en Technitium — ⛔ NO APLICA

> La ruta `registro.campus.dpdns.org:8443` ya está asignada (proxy
> compartido). Referencia histórica — usa el nombre hipotético
> `registro-g2.campus.dpdns.org`.

Objetivo: `registro-g2.campus.dpdns.org` → `10.77.2.10`.

- [ ] Abrir `http://dns.campus.dpdns.org:5380` con la VPN conectada
- [ ] Login con el usuario/clave entregado (o usar el API token)
- [ ] Ir a la zona `campus.dpdns.org` → **Add Record**:
  - Type: `A` · Name: `registro-g2` · Value: `10.77.2.10` · TTL: default
- [ ] Si la zona propia es otra (ej. `g2.campus.dpdns.org`), crear el registro dentro de ella
- [ ] **Verificar** (repetir desde otro equipo del grupo si se puede):
  ```sh
  nslookup registro-g2.campus.dpdns.org
  # → 10.77.2.10
  ping registro-g2.campus.dpdns.org   # responde por la IP VPN
  ```
- [ ] Si el DNS no resuelve tras 5 min: `ipconfig /flushdns` y reintentar

## 2. Certificado TLS — instalar en nginx — ⛔ NO APLICA

> El cert `*.campus.dpdns.org` lo termina el proxy; el nuestro solo aplica
> al fallback directo `:9443`. Referencia histórica.

Objetivo: nginx sirve el cert real de la CA del ecosistema en `:9443`.

- [ ] Copiar los archivos entregados (renombrar si hace falta):
  ```
  deploy/certs/server.crt   ← certificado público (o fullchain .pem)
  deploy/certs/server.key   ← llave privada
  ```
- [ ] Verificar que el cert cubre el dominio:
  ```sh
  openssl x509 -in deploy/certs/server.crt -noout -subject -ext subjectAltName
  # Debe listar DNS:registro-g2.campus.dpdns.org (o *.campus.dpdns.org)
  ```
- [ ] Verificar que cert y llave son pareja:
  ```sh
  openssl x509 -in deploy/certs/server.crt -noout -modulus | openssl md5
  openssl rsa  -in deploy/certs/server.key  -noout -modulus | openssl md5
  # Los dos hashes deben ser IDÉNTICOS
  ```
- [ ] Permisos: la llave debe ser legible por el contenedor nginx
  (`chmod 644 deploy/certs/server.key` en Linux; en Windows da igual)
- [ ] Reiniciar solo nginx:
  ```sh
  cd deploy
  docker compose restart nginx
  docker compose ps nginx   # Up
  ```
- [ ] **Verificar** — ya no debe decir "self-signed":
  ```sh
  curl -v https://registro.campus.dpdns.org:8443/api/v1/health   # vía proxy: cert wildcard válido
  # (el cert propio en deploy/certs solo aplica al fallback directo :9443)
  # "SSL certificate verify ok" y {"status":"ok"}
  ```

> Si el cert viene como `.pem` único con cert+cadena+llave, hay que separarlo
> (`openssl x509`, `openssl rsa`) o pedir los dos archivos por separado.

## 3. Cliente OIDC en el IdP del campus (auditoría)

El endpoint activo es `https://10.77.1.10:8444/oidc`. El cliente ya está
configurado; esta sección sirve para auditar una futura rotación.

- [ ] **Clients → Create client** (o abrir el existente `registro-g2`):
  - Client ID: `registro-g2` (o el entregado)
  - Client authentication: **ON** (confidential — el canje lo hace el backend con secret)
  - Standard flow: **ON** · Direct access grants: OFF
- [ ] **Valid redirect URIs** — registrar TODAS las variantes que se vayan a usar
  (deben coincidir **exactamente**: esquema + host + puerto + path):
  ```
  https://registro.campus.dpdns.org:8443/
  https://registro.campus.dpdns.org:8443/*
  https://registro.campus.dpdns.org/*
  https://10.77.2.10:9443/
  ```
  > Recomendado: `VITE_IDP_REDIRECT_URI`/`AUTH_REDIRECT_URI` **vacíos** → el
  > frontend envía `location.origin` dinámicamente y cualquier origen listado
  > funciona sin rebuild. Aun así, en Keycloak conviene registrar la variante
  > con y sin `:9443` por si el puerto cambia.
- [ ] Copiar el **client_secret** (pestaña Credentials)
- [ ] Anotar el `aud` real de los access tokens: hacer login de prueba en la
  app de referencia del docente (`registro.campus.dpdns.org:8443`) o pedir al
  docente el audience mapper. El default de Keycloak suele ser `account`.
- [ ] **Descubrir los endpoints reales** (no asumir — pueden diferir):
  ```sh
  curl -k https://10.77.1.10:8444/oidc/.well-known/openid-configuration
  # Anotar: issuer, authorization_endpoint, token_endpoint, jwks_uri, end_session_endpoint
  ```

## 4. Variables de entorno

### 4a. `deploy/env/.env` (lo que leen los contenedores app)

Actualizar las líneas de identidad — valores concretos para el ecosistema campus:

```ini
APP_FQDN=registro.campus.dpdns.org
CORS_ALLOWED_ORIGINS=https://registro.campus.dpdns.org:8443,https://10.77.2.10:9443

# Identidad OIDC Campus — activo
AUTH_ISSUER=https://10.77.1.10:8444
AUTH_JWKS_URL=<JWKS Campus configurado en privado>
AUTH_AUDIENCE=account                 # ← confirmar el aud real del paso 3
AUTH_CLIENT_ID=<client_id configurado en privado>
AUTH_CLIENT_SECRET=<secreto entregado>
AUTH_REDIRECT_URI=https://registro.campus.dpdns.org:8443/   # debe coincidir con redirect registrada
IDENTIDAD_API_URL=https://10.77.1.10:8444/oidc
```

- [x] `APP_ENV_MODE=INTERNET` — **ya activo** (dic-2026): cookies `Secure` +
      verify TLS saliente. Es lo correcto tras el proxy con cert válido —
      y obligatorio si el ecosistema migra a `campus.ues` con CA propia
      (verify fallaría con certs internos si siguiera INTRANET... en cuyo
      caso revisar).
- [x] `APP_ENTORNO=PRUEBAS` — activo. ⚠️ NO poner `PRODUCCION`: eso
      desactiva STUB y las APIs de Colecturía/Biblioteca/Proceso de grado
      darían 503 porque el docente no entrega esas integraciones.
- [x] `INTEGRACION_MODO=STUB` (+ `INTEGRACION_MODO_REAL=BIBLIOTECA,CATALOGOS`)
- [x] `KC_*` no aplica al despliegue INTERNET (el Keycloak local queda como
      perfil `idp` de respaldo); `AUTH_*`/`IDENTIDAD_API_URL` apuntan a Campus

### 4b. `deploy/.env` (interpolación de compose + build args del frontend)

```ini
HTTP_PORT=8080
HTTPS_PORT=9443                       # mantener 9443 mientras vpnserver_x64 ocupe 443
DOMAIN=localhost                     # solo cert interno del fallback directo (el TLS oficial lo hace el proxy :8443)

VITE_IDP_AUTHORIZE_URL=https://10.77.1.10:8444/oidc/authorize
VITE_IDP_CLIENT_ID=<client_id campus>
VITE_IDP_REDIRECT_URI=                # VACÍO = location.origin dinámico (recomendado)
```

- [ ] Decisión de puerto tomada y **consistente**: si se mantiene `9443`, las
      redirect URIs del client deben llevar `:9443`. Si se libera el 443
      (detener `vpnserver_x64`), cambiar `HTTPS_PORT=443`, las URIs sin
      puerto, y el cert debe cubrir el dominio sin puerto (los puertos no
      afectan al cert — solo al match de redirect).

### 4c. Secretos

- [ ] `AUTH_CLIENT_SECRET`, claves de usuarios de prueba y cualquier credencial
      entregada → anotarla en `secrets/credenciales.md` (§4 IdP campus),
      **nunca** en `docs/` commiteados ni en este checklist.

## 5. Rebuild y despliegue

```sh
cd deploy
docker compose up -d --build     # reconstruye nginx (frontend con VITE_IDP_*)
docker compose ps                # nginx + app1/2/3 + redis + postgres: Up/healthy
docker compose logs app1 --tail 20   # sin errores de arranque
```

- [ ] `docker compose ps` → todo `Up` (postgres/redis `healthy`)
- [ ] El frontend nuevo quedó horneado: `curl -sk https://10.77.2.10:9443/ | grep -o 'assets/[^"]*\.js'` y verificar que el JS contiene el authorize del campus (o simplemente probar el login en §7)

## 6. Verificación técnica (antes del login)

```sh
# 1. DNS + cert válidos (ruta oficial ya activa)
curl -v https://registro.campus.dpdns.org:8443/api/v1/health
#    → SSL certificate verify ok · {"status":"ok"}

# 2. Discovery del IdP Campus (desde el host, VPN conectada)
curl -k https://10.77.1.10:8444/oidc/.well-known/openid-configuration | head -20
#    → JSON con issuer/authorization_endpoint/token_endpoint/jwks_uri
#    → el "issuer" debe ser EXACTAMENTE lo que pusiste en AUTH_ISSUER

# 3. El backend (dentro de Docker) alcanza el IdP y su JWKS
#    Consultar la URL configurada (no imprimir secretos ni tokens):
docker compose exec app1 python -c "from app.core.config import settings; print(settings.auth_jwks_url)"
#    Luego comprobar esa URL desde el contenedor con la CA Campus instalada.
#    Si falla: revisar VPN, deploy/certs/campus-ca.crt y AUTH_JWKS_URL.

# 4. Balanceo sigue rotando
for i in 1 2 3 4; do curl -sk https://10.77.2.10:9443/api/v1/info | grep -o 'app.'; done
#    → mezcla de app1/app2/app3
```

- [ ] DNS resuelve · cert válido · discovery OK · JWKS accesible desde el contenedor · balanceo OK

## 7. Cuentas Campus en `cuentas` (subs del IdP)

El login OIDC falla con `ERR_ACCESO_DENEGADO` si el `sub` del token no
existe en `cuentas`. Las cuatro cuentas Campus del grupo 1/3 ya están dadas
de alta y activas; este apartado sirve para reconciliación futura, siempre
desde los archivos privados y sin pegar `sub` en documentación.

### Opción A — Monitor CRUD (recomendado)

Con el stack Docker arriba (lo más simple — no requiere puertos publicados):

```sh
python scripts/ops.py monitor --sin-navegador   # o con navegador
# → http://localhost:8090  (contenedor efímero tpi115-monitor)
```

Equivale al botón "Panel monitor" del launcher y a `Monitor.bat`. También
sirve la vía manual si los puertos están publicados:

```sh
pip install -r monitor/requirements.txt   # solo la primera vez
MONITOR_DATABASE_URL=postgresql://tpi115:<clave-migrador>@localhost:5432/tpi115 \
REDIS_URL=redis://localhost:6379/0 \
python monitor/app.py
# → http://localhost:8090
```

> Postgres/Redis no publican puerto al host: `ops monitor` evita el problema
> corriendo dentro de la red Docker. Si usas la vía manual y `localhost:5432`
> no conecta, publica temporalmente `5432:5432`/`6379:6379` en compose.

- [ ] Abrir `http://localhost:8090` → tabla **Cuentas** → **+ Nueva fila**
- [ ] Por cada usuario de prueba: `sub` = UUID del IdP (lo da el docente o
      Keycloak admin → Users → ID), `rol`, `titular_id` según tabla de abajo,
      `activa` = ✓
- [ ] O usar **⚙ Utilidades → Alta manual de cuenta** (sub + rol +
      identificador de titular)

### Opción B — SQL directo (migrador `tpi115`)

```sql
INSERT INTO cuentas (sub, titular_id, rol, activa) VALUES
  ('<SUB_USUARIO_1>', <id_titular>, 'ESTUDIANTE',   true),
  ('<SUB_USUARIO_2>', <id_titular>, 'ENCARGADO',    true)
ON CONFLICT (sub) DO UPDATE SET rol = EXCLUDED.rol, activa = true;
```

`titular_id` según el rol de la persona de prueba (los titulares ya existen
en el seed):

| Rol | `titular_id` |
|-----|--------------|
| ESTUDIANTE | id de `ST24001` (o cualquier estudiante del seed) |
| DOCENTE | id de `DO24001` |
| EMPLEADO | id de `EM24001` |
| ENCARGADO / ADMINISTRADOR | puede ser NULL (`ck_cuenta_titular`) o un titular |

```sql
-- ids de referencia
SELECT id, identificador FROM titulares WHERE identificador IN
  ('ST24001','DO24001','EM24001','EN24001','AD24001','OIDCEST01');
```

- [ ] Verificar en el monitor: Cuentas → buscar por `sub` → fila activa
- [ ] Verificar en BD: `SELECT sub, rol, activa FROM cuentas WHERE sub LIKE '<uuid>%'`

## 8. Prueba de login de punta a punta

- [x] Abrir `https://registro.campus.dpdns.org:8443` en el navegador
      (VPN conectada) → **sin advertencia de certificado**
- [x] Click en **"Iniciar sesión con tu cuenta institucional"** → redirige al
      IdP Campus (el navegador debe confiar en `campus-ca.crt`)
- [ ] Ingresar con una cuenta disponible → vuelve a la app con `?code=` →
      el backend canjea en `IDENTIDAD_API_URL` → sesión creada
- [ ] La app muestra el expediente del titular asociado (según el rol:
      estudiante ve su carné/citas; encargado ve panel staff)
- [ ] **Logout**: menú → cerrar sesión → se revoca la sesión local; pulsar
      **Probar con otra cuenta** y comprobar que el siguiente inicio envía
      `prompt=login` (Campus no ofrece logout global)
- [ ] Login STUB sigue funcionando por `https://10.77.2.10:9443` si se usa
      `estudiante_test` (fallback de desarrollo — el botón OIDC aparece
      siempre que `VITE_IDP_AUTHORIZE_URL` esté definido; el login manual
      solo sale sin IdP. Si ambos deben coexistir, evaluar con el docente)

> Si el login rebota con `ERR_NO_AUTENTICADO`/`ERR_ACCESO_DENEGADO`:
> - canje rechazado → `AUTH_CLIENT_SECRET`/`client_id` incorrectos, CA Campus
>   no confiada o `redirect_uri` no registrada exactamente igual
> - `ERR_TOKEN_INVALIDO` → `AUTH_ISSUER` no coincide con el `iss` real, o
>   `AUTH_JWKS_URL`/`AUTH_AUDIENCE` mal
> - `La cuenta no existe o está inactiva` → revisar la vinculación privada por
>   `issuer + sub` y el rol; no copiar el `sub` desde los logs

## 9. Verificación con el resto del grupo + PWA

- [ ] Cada integrante del grupo (con su usuario VPN) abre
      `https://registro.campus.dpdns.org:8443` → cert válido, login OIDC
- [ ] Desde `https://10.77.2.10:9443` también funciona (fallback por IP)
- [ ] **PWA instalable**: en Chrome/Android "Instalar app" — con cert válido
      el Service Worker registra sin excepciones (con autofirmado había que
      aceptar la advertencia antes)
- [ ] Lighthouse/DevTools → Application → Service Worker: `activated`,
      sin errores de certificado
- [ ] Prueba de carga PNF-01 (si toca en esta ventana):
      `python scripts/ops.py monitor` → Utilidades → "Generar tokens.json" →
      `k6 run -e BASE_URL=https://registro.campus.dpdns.org:8443 tests/load/pnf01_concurrencia.js`

## 10. Actualizar documentación y commitear

- [ ] `docs/vpn/DESPLIEGUE-VPN.md`:
  - §1 tabla: URL → `https://registro.campus.dpdns.org:8443` (ya hecho), cert → wildcard del proxy (ya hecho)
  - §4 "Pendiente del docente" → conservar como historial; la entrega Campus
    ya fue ejecutada y las cuentas están vinculadas en los archivos privados
  - §6 acceso del grupo → nueva URL
- [ ] `docs/procedimientos/01-integracion-docente.md` → nota de estado
- [ ] `docs/manuales/riesgos.md` → actualizar riesgos cubiertos (§ IdP/cert)
- [ ] `secrets/credenciales.md` → registrar client_secret y subs del campus (§4)
- [ ] Commit de los `.md` actualizados (los `.env`/certs NO se commitean)

## 11. Si el docente entrega solo parte

| Pieza que llega | Se activa | Resultado |
|---|---|---|
| ~~Solo DNS~~ ya no aplica | — | La ruta `registro.campus.dpdns.org:8443` ya está asignada (proxy compartido) |
| ~~DNS + cert~~ ya resueltos | — | Cert wildcard del proxy, sin gestión propia |
| DNS + cert + OIDC | §3–9 | Sistema completo con identidad real del campus |
| Cliente OIDC Campus + usuarios vinculados | §3–9 | **Estado actual**: URL oficial + cert válido + login OIDC Campus activo |
| Solo usuarios de prueba | §7 | Solo sirve junto con el client OIDC |

Prioridad: **renovar la CA Campus y cerrar la prueba interactiva**; después
completar las integraciones restantes antes de PRODUCCION.

## 12. Rollback (si algo falla tras el cambio)

```sh
# 1. Restaurar config y certs previos
cp deploy/env/.env.pre-credenciales.bak deploy/env/.env
cp deploy/.env.pre-credenciales.bak deploy/.env
cp deploy/certs/server.crt.autofirmado.bak deploy/certs/server.crt
cp deploy/certs/server.key.autofirmado.bak deploy/certs/server.key

# 2. Rebuild con los VITE_IDP_* anteriores (o vacíos para volver a STUB)
cd deploy && docker compose up -d --build

# 3. Verificar que volvió el estado anterior
curl -k https://10.77.2.10:9443/api/v1/health
```

> La BD y Redis no se tocan en este procedimiento — el rollback es solo de
> configuración. Las cuentas OIDC insertadas en §7 pueden quedarse (no
> afectan el modo STUB) o borrarse desde el monitor si se quiere limpio.
