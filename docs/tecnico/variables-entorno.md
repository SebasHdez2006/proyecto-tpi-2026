# Catálogo de variables de entorno y secretos

> Estado: **En revisión**. Inventario completo de parámetros por archivo y
> componente, **sin valores sensibles** (los secretos viven en
> `deploy/env/.env` local y `secrets/` — ambos gitignored). Ver
> [`seguridad.md`](seguridad.md) §7 para la política de secretos.

## 0. Mapa de archivos

| Archivo | Quién lo lee | Versionado |
|---|---|---|
| `deploy/env/.env.intranet` / `.env.internet` | Plantilla del `env_file` de los contenedores `app*` y `postgres` | ✅ sí (sin secretos) |
| `deploy/env/.env` | Copia de trabajo del anterior (`cp` al desplegar) | ❌ gitignored |
| `deploy/.env` | Interpolación `${VAR}` de `docker-compose.yml` (puertos, args de build, Keycloak) | ❌ gitignored |
| `launcher/config.json` | Preferencias del launcher (IPs, dominios, claves OIDC) | ❌ gitignored |
| Variables de proceso | `monitor/`, `database/seed/`, `scripts/oidc/` | — |

---

## 1. `deploy/env/.env` — configuración de la aplicación

Leído por los contenedores `app1/2/3` (vía `env_file`) y parcialmente por
`postgres`. Fuente de los defaults: `backend/app/core/config.py`.

### 1.1 Modo y entorno

| Variable | Default | Valores | Efecto |
|---|---|---|---|
| `APP_ENV_MODE` | `INTRANET` | `INTRANET` / `INTERNET` | Modo de red: cookies `Secure`, `verify` TLS saliente, flags de transporte (RNF-09) |
| `APP_ENTORNO` | `DESARROLLO` | `DESARROLLO` / `PRUEBAS` / `PRODUCCION` | En `PRODUCCION` el modo STUB se desactiva; seed solo si `PRUEBAS`/`DESARROLLO` |
| `APP_FQDN` | `localhost` | FQDN público | Usado en URLs generadas (logout IdP, enlaces) |
| `APP_NAME` | — | texto | Nombre visible de la app |
| `ENVIRONMENT` | — | texto | Etiqueta de despliegue (informativa) |
| `APP_NODE_ID` / `NODE_ID` | `nodo1` / `app1..3` | id | Identidad del nodo — lo muestra `/api/v1/info` (compose lo fija por servicio) |
| `DOMAIN` | `localhost` | dominio | Dominio del despliegue (también en `deploy/.env`) |
| `ACME_EMAIL` | `""` | email | Email paraLet's Encrypt (referencia futura) |

### 1.2 Topología

| Variable | Default | Efecto |
|---|---|---|
| `NODOS_APP` | `app1:8443,app2:8443,app3:8443` | Lista de nodos del clúster (health/balanceo interno) |

### 1.3 Base de datos y Redis

| Variable | Default | Efecto |
|---|---|---|
| `DATABASE_URL` | `postgresql+psycopg://app_user:***@localhost:5432/carne_db` | Cadena SQLAlchemy de la app (`app_user`, mínimo privilegio) |
| `DB_SSLMODE` | `prefer` | Modo TLS de la conexión Postgres |
| `DB_SSLROOTCERT` | `""` | CA raíz para TLS de Postgres |
| `REDIS_URL` | `redis://localhost:6379/0` | Store de sesiones/rate-limit |
| `REDIS_TLS` | `false` | TLS en la conexión Redis |
| `REDIS_CA_FILE` | `""` | CA raíz para TLS de Redis |
| `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` | — | Credenciales del contenedor `postgres` (las consume la imagen oficial, no `config.py`) |

### 1.4 Identidad OIDC

En el despliegue vigente (`INTERNET` + `PRUEBAS`), el issuer activo es
Campus (`https://10.77.1.10:8444`) y la base OIDC es
`https://10.77.1.10:8444/oidc`. Los valores reales de cliente y secretos no
se escriben aquí.

| Variable | Default | Efecto |
|---|---|---|
| `AUTH_ISSUER` | `""` | Issuer OIDC esperado en los tokens (vacío = STUB de login) |
| `AUTH_JWKS_URL` | `""` | Endpoint JWKS para validar firma RS256 |
| `AUTH_AUDIENCE` | `carne-api` | `aud` esperado |
| `AUTH_CLIENT_ID` | `carne-pwa` | Client OIDC del BFF |
| `AUTH_CLIENT_SECRET` | `""` | **Secreto** — canje `code`→`token` (solo backend) |
| `AUTH_CLIENT_AUTH_METHOD` | `post` | Método del client authentication; Campus usa `basic` (`client_secret_basic`) |
| `AUTH_REDIRECT_URI` | `""` | `redirect_uri` registrado en el IdP |
| `AUTH_ACCESS_TTL_MIN` | `15` | TTL del access token IdP |
| `AUTH_REFRESH_TTL_HOURS` | `8` | TTL del refresh token |
| `AUTH_REFRESH_ENABLED` | `false` | Campus no entrega refresh token; permanece apagado |
| `AUTH_LOGOUT_ENDPOINT` | `""` | Vacío para Campus, que no ofrece logout global |
| `CAMPUS_CA_FILE` | `""` | CA usada para las llamadas TLS al IdP Campus; en Docker `/run/certs/campus-ca.crt` |
| `OIDC_TRANSACTION_TTL_SECONDS` | `300` | TTL de state/nonce/PKCE guardados en Redis |
| `IDENTIDAD_API_URL` | `""` | Base OIDC del IdP (`…/protocol/openid-connect`) para el canje `code`→`token`; vacío → login STUB |
| `IDENTIDAD_CUENTAS_API_URL` | `""` | INT-06: base REST de la API de cuentas del sistema de identidad (POST `/cuentas`, `/cuentas/{sub}/inactivacion`); vacío → sin alta/baja remota |
| `IDENTIDAD_API_TOKEN` | `""` | **Secreto** — Bearer de servicio saliente hacia la API de cuentas (INT-06) |
| `CATALOGOS_API_URL` | `""` | Base del servicio de Catálogos (INT-07): `/facultades`, `/carreras?facultad=`; escuelas solo por compatibilidad |
| `CATALOGOS_API_TOKEN` | `""` | **Secreto** — Bearer de servicio saliente hacia Catálogos (INT-07) |

### 1.5 Sistemas externos

| Variable | Default | Efecto |
|---|---|---|
| `COLECTURIA_API_URL` / `_TOKEN` | `""` | Solvencia de pagos (INT-01) |
| `BIBLIOTECA_API_URL` / `_TOKEN` | `""` | Multas de biblioteca (INT-02) |
| `PROCESO_GRADO_API_URL` / `_TOKEN` | `""` | Datos académicos (INT-05, ofrecida) |
| `INTEGRACION_MODO` | `STUB` | `STUB` / `REAL` (prohibido STUB en producción) |
| `INTEGRACION_MODO_REAL` | `""` | Servicios forzados a REAL con modo global STUB (lista separada por comas: `COLECTURIA`, `BIBLIOTECA`, `CATALOGOS`, `IDENTIDAD`) — integración gradual por grupo |
| `INTEGRACION_TIMEOUT_MS` | `5000` | Timeout por llamada externa |
| `INTEGRACION_REINTENTOS_GET` | `2` | Reintentos (solo GET, nunca escrituras) |

### 1.6 Seguridad, reglas y negocio

| Variable | Default | Efecto |
|---|---|---|
| `CORS_ALLOWED_ORIGINS` | `https://localhost` | Orígenes permitidos (lista separada por comas) |
| `FOTO_MAX_MB` | `5` | Tope efectivo de subida de foto (RN-14); nginx admite hasta 6m en `/api/` |
| `RATE_LOGIN_POR_MIN` | `5` | Rate limit de `POST /sesion` por IP |
| `RATE_API_POR_SEG` | `30` | Rate limit general por IP |
| `CARNE_QR_HMAC_SECRET` | `""` | **Secreto** — firma HMAC-SHA256 del QR del carné |
| `SESSION_TTL_SECONDS` | `28800` | TTL de la sesión en Redis (8 h) |
| `SESSION_COOKIE_NAME` | `carne_sesion` | Nombre de la cookie de sesión |
| `ARANCEL_MATRICULA` | `10.00` | Cuota de referencia mostrada (RN-04) |
| `ARANCEL_RENOVACION_ESTUDIANTE` | `3.00` | Derecho de renovación — estudiante |
| `ARANCEL_RENOVACION_DOCENTE_EMPLEADO` | `5.00` | Derecho de renovación — staff |
| `ARANCEL_PRIMERA_EMISION` | `0.00` | Derecho de primera emisión |
| `CARNE_VIGENCIA_DIAS` | `365` | Vigencia del carné emitido |
| `SERVICE_API_KEY` | `""` | Fallback dev para APIs ofrecidas si `clientes_servicio` está vacío |
| `CONSUMO_API_LOG` | `true` | Registrar cada petición HTTP en `consumo_api` (observabilidad del consumo; `false` la desactiva) |

### 1.7 Variables presentes en la plantilla pero NO leídas por el código actual

| Variable | Nota |
|---|---|
| `OIDC_ISSUER`, `OIDC_CLIENT_ID`, `OIDC_AUDIENCE` | Legado de la plantilla de Fase 0; la config OIDC real usa `AUTH_*` + `IDENTIDAD_API_URL` (el launcher las traduce) |
| `EXTERNAL_API_TIMEOUT_SECONDS` | Legado; el timeout real es `INTEGRACION_TIMEOUT_MS` |
| `VITE_API_BASE` | Arg de **build** del frontend (`/api/v1`); no la lee el backend |
| `VITE_CDN_BASE_URL` | Doble uso: arg de build del frontend **y** `vite_cdn_base_url` en `config.py` (§1.6) |
| `CDN_BASE_URL` | Legado; el frontend usa `VITE_CDN_BASE_URL` |

---

## 2. `deploy/.env` — interpolación de docker compose

Leído por el CLI de compose para `${VAR}` en `docker-compose*.yml`.

| Variable | Default | Efecto |
|---|---|---|
| `HTTP_PORT` | `8080` | Puerto host → nginx :80 (redirect a HTTPS) |
| `HTTPS_PORT` | `443` | Puerto host → nginx :443 (TLS). En el servidor del grupo: `9443` (el 443 lo ocupa `vpnserver_x64`) |
| `DOMAIN` | `localhost` | `server_name`/hostname público |
| `VITE_IDP_AUTHORIZE_URL` | `""` | URL `/authorize` del IdP para el frontend (build arg) |
| `VITE_IDP_CLIENT_ID` | `""` | client_id OIDC visible en el frontend |
| `VITE_IDP_REDIRECT_URI` | `""` | redirect OIDC; vacío = `location.origin` |
| `VITE_FOTO_MAX_MB` | `5` | Tope de foto que valida el frontend — **espejo de `FOTO_MAX_MB`** del backend (`deploy/env/.env`); mantener iguales |
| `KC_HOSTNAME` | `http://10.77.2.10:8081` | Hostname del Keycloak (perfil `idp`) |
| `KC_ADMIN` / `KC_ADMIN_PASSWORD` | `admin`/`admin` | Bootstrap admin de Keycloak — **cambiar en uso real** |

---

## 3. Build del frontend (args del Dockerfile nginx)

| Variable | Default | Efecto |
|---|---|---|
| `VITE_API_BASE` | `/api/v1` | Base de la API en `api.js` |
| `VITE_CDN_BASE_URL` | `/` | Base de assets estáticos (CDN propio en internet) |
| `VITE_IDP_AUTHORIZE_URL` | `""` | Activa el botón de login OIDC en `Login.jsx` |
| `VITE_IDP_CLIENT_ID` | `""` | client_id OIDC del frontend |
| `VITE_IDP_REDIRECT_URI` | `""` | redirect URI OIDC |
| `VITE_FOTO_MAX_MB` | `5` | Tope de foto validado en `Fotos.jsx` (espejo de `FOTO_MAX_MB`) |

---

## 4. Keycloak (perfil `idp`, solo INTRANET)

Definido en `docker-compose.intranet.yml`; consumido por la imagen oficial.

| Variable | Default | Efecto |
|---|---|---|
| `KC_HOSTNAME` | `http://10.77.2.10:8081` | Issuer/URLs públicas del IdP |
| `KC_HOSTNAME_STRICT` | `"false"` | No exigir hostname estricto |
| `KC_HTTP_ENABLED` | `"true"` | HTTP interno (TLS lo da nginx si aplica) |
| `KC_BOOTSTRAP_ADMIN_USERNAME` / `_PASSWORD` | `admin`/`admin` | Admin inicial del realm |

---

## 5. `monitor/` — panel CRUD local (:8090)

| Variable | Default | Efecto |
|---|---|---|
| `MONITOR_DATABASE_URL` | — | Cadena Postgres del monitor (prioridad 1) |
| `SEED_DATABASE_URL` / `ADMIN_DATABASE_URL` / `DATABASE_URL` | — | Fallbacks de conexión |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis para tokens/sesiones de prueba |
| `MONITOR_PORT` | `8090` | Puerto del panel |
| `KC_ADMIN_URL` | `http://localhost:8081` | Admin API del Keycloak (sync de usuarios) |
| `KC_ADMIN_USER` / `KC_ADMIN_PASSWORD` | `admin`/`admin` | Credenciales admin |
| `KC_REALM` | `tpi115` | Realm OIDC |

---

## 6. Seed y scripts

| Variable | Consumidor | Efecto |
|---|---|---|
| `APP_ENTORNO` | `seed_data_v2.py` | Solo siembra datos en `PRUEBAS`/`DESARROLLO` |
| `SEED_DATABASE_URL` / `ADMIN_DATABASE_URL` / `DATABASE_URL` | seed, monitor | Cadena Postgres (fallbacks en orden) |
| `QR_FIRMA_SECRET` | seed | Firma de QR de carnés semilla (aleatorio si vacío) |
| `TPI_SERVICIO_SUFijo` | seed | Sufijo fijo de claves `svc_` (aleatorio si vacío) |
| `OIDC_CUENTAS_JSON` | seed | JSON `[{sub, rol, titular}]` para sincronizar cuentas OIDC |
| `OIDC_SUBS_DEFAULT` | seed | Subs por defecto del realm `tpi115` |
| `KC_ADMIN_URL` / `KC_ADMIN_USER` / `KC_ADMIN_PASSWORD` / `KC_REALM` | seed + monitor | Lectura del realm para sincronizar usuarios |
| `OIDC_CLIENT_SECRET` | `scripts/oidc/keycloak_setup.py` | client_secret del cliente `carne-pwa` |
| `OIDC_PASS_ESTUDIANTE` / `_ENCARGADO` / `_ADMIN` | `keycloak_setup.py` | Claves de usuarios de prueba |
| `OIDC_TEST_USER` / `_PASS` / `_USER2` / `_PASS2` | `test_oidc_*.py` | Credenciales para pruebas E2E OIDC |

---

## 7. Reglas

1. **Nunca versionar valores reales**: `deploy/env/.env`, `deploy/.env`,
   `launcher/config.json`, `secrets/` están gitignored.
2. **Secretos** (tokens `*_API_TOKEN`, `AUTH_CLIENT_SECRET`,
   `CARNE_QR_HMAC_SECRET`, passwords DB, claves VPN): solo en `.env`
   local y gestor del equipo — ver `seguridad.md` §7 y
   [credenciales-secretos.md](../politicas/credenciales-secretos.md).
3. **Cambiar de entorno** = copiar la plantilla `env/.env.<modo>` a
   `env/.env` + el override compose correspondiente (ADR-0006).
