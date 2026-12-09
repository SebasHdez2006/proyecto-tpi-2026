# Procedimiento 05 — Cómo se trabaja en INTRANET e INTERNET

> Caso: entender la diferencia entre los dos modos de despliegue, qué está
> activo hoy, y cómo cambiar de uno a otro. La regla rectora del proyecto:
> **un solo código, dos despliegues** — nada en el código depende del
> entorno; todo cambia por `.env` y overrides de compose.

## 0. Los 3 interruptores de entorno

El comportamiento lo definen **tres variables independientes** en
`deploy/env/.env` (el `env_file` de los contenedores):

| Variable | Valores | Qué controla |
|---|---|---|
| `APP_ENV_MODE` | `INTERNET` \| `INTRANET` | Transporte: cookies `Secure`, verificación TLS saliente, tipo de cert esperado |
| `APP_ENTORNO` | `PRODUCCION` \| `PRUEBAS` \| `DESARROLLO` | Madurez: **`PRODUCCION` desactiva el modo STUB** (obliga IdP y APIs reales) |
| `INTEGRACION_MODO` | `STUB` \| `REAL` | Si las APIs externas (Colecturía/Biblioteca/Catálogos) se simulan o se llaman de verdad |

> Las plantillas `deploy/env/.env.intranet` y `.env.internet` ya usan los
> nombres actuales (`APP_*`, `AUTH_*`, `INTEGRACION_*`). **Ojo**: los secretos
> van como placeholder — se completan desde `secrets/credenciales.md`
> (gitignored), nunca se versionan. Las variables de interpolación de compose
> (puertos, `DOMAIN`, `VITE_IDP_*`) tienen su propia plantilla:
> `deploy/.env.example`.

Los dos modos de despliegue lado a lado:

```mermaid
flowchart LR
    subgraph intranet["INTRANET — activo hoy"]
        I1["VPN 10.77.2.10<br/>HTTPS :9443"]
        I2["cert autofirmado / CA interna"]
        I3["IdP: Keycloak local :8081<br/>(campus pendiente)"]
        I4["APP_ENV_MODE=INTRANET<br/>APP_ENTORNO=DESARROLLO/PRUEBAS<br/>INTEGRACION_MODO=STUB"]
    end
    subgraph internet["INTERNET — referencia"]
        N1["dominio público<br/>HTTPS :443"]
        N2["cert Let's Encrypt"]
        N3["IdP externo o campus"]
        N4["APP_ENV_MODE=INTERNET<br/>APP_ENTORNO=PRODUCCION<br/>INTEGRACION_MODO=REAL"]
    end
    intranet -.->|"mismo código,<br/>solo cambian .env + compose"| internet
```

## 1. Modo INTRANET (el que usamos hoy)

**Contexto**: la app corre en la VPN del aula (`10.77.2.10`), dentro de la
red del campus. Identidad prevista: Keycloak propio del ecosistema
`idp.campus.dpdns.org` (aún pendiente del docente).

### Config actual (`deploy/env/.env`)

```ini
APP_ENV_MODE=INTRANET
APP_ENTORNO=DESARROLLO          # o PRUEBAS para la defensa
INTEGRACION_MODO=STUB
INTEGRACION_MODO_REAL=BIBLIOTECA   # INT-02 real (grupo 4); resto sigue en STUB
BIBLIOTECA_API_URL=https://10.77.4.10:9443/api/v1
IDENTIDAD_API_URL=http://keycloak:8080/realms/tpi115/protocol/openid-connect
AUTH_JWKS_URL=http://keycloak:8080/realms/tpi115/protocol/openid-connect/certs
AUTH_ISSUER=http://10.77.2.10:8081/realms/tpi115   # = KC_HOSTNAME del IdP local
```

> El IdP es el **Keycloak local** (perfil `idp`, `:8081`); el campus
> `idp.campus.dpdns.org` queda como destino final cuando el docente entregue
> el `client_id`/`secret` (proc. `01`).

### Qué implica INTRANET en el código

| Comportamiento | Valor en INTRANET |
|---|---|
| Cookies `Secure` | **OFF** (`secure = APP_ENV_MODE=="INTERNET"`) — en la VPN el canal ya es cifrado por la VPN y el cert es autofirmado |
| Verificación TLS saliente (`httpx verify`) | `verify = APP_ENV_MODE=="INTERNET"` → **False**: acepta certs de CA interna (step-ca) sin quejarse |
| Cert esperado | CA interna o autofirmado (mkcert/local) |
| IdP esperado | Keycloak propio del campus (o el del perfil `idp` local) |

## 2. Modo INTERNET (referencia — no desplegado aún)

**Contexto**: la app expuesta a internet público con dominio real, cert
Let's Encrypt y un IdP externo (Google/Auth0/Entra) o el del campus.

### Config objetivo

```ini
APP_ENV_MODE=INTERNET
APP_ENTORNO=PRODUCCION          # desactiva STUB
INTEGRACION_MODO=REAL           # llama APIs verdaderas de Colecturía/Biblioteca
IDENTIDAD_API_URL=https://<idp-real>/protocol/openid-connect
AUTH_JWKS_URL=https://<idp-real>/.../certs
AUTH_ISSUER=https://<idp-real>
AUTH_CLIENT_ID=<client>
AUTH_CLIENT_SECRET=<secret>
COLECTURIA_API_URL=https://...  COLECTURIA_API_TOKEN=...
BIBLIOTECA_API_URL=https://...  BIBLIOTECA_API_TOKEN=...
CATALOGOS_API_URL=https://...
CORS_ALLOWED_ORIGINS=https://<dominio>
```

### Qué cambia en INTERNET

| Comportamiento | Valor en INTERNET |
|---|---|
| Cookies `Secure` | **ON** — solo viajan por HTTPS |
| Verificación TLS saliente | **ON** (`verify=True`) — solo certs públicos válidos |
| Cert | Let's Encrypt (público) — `deploy/certs/server.crt` real |
| IdP | Externo o el del campus vía internet |
| STUB | **Prohibido** — `APP_ENTORNO=PRODUCCION` lo desactiva; sin APIs reales → 503 |

## 3. Tabla comparativa de comportamiento

| Aspecto | INTRANET (hoy) | INTERNET (futuro) |
|---|---|---|
| URL | `https://10.77.2.10:9443` | `https://<dominio>/` |
| Cert | autofirmado / mkcert / CA interna | Let's Encrypt válido |
| Login | STUB (identificador) → OIDC campus pendiente | OIDC real obligatorio |
| Cookies `Secure` | off | on |
| TLS saliente verify | off (CA interna) | on |
| Colecturía/Biblioteca | STUB (`stubs_map.json`) | REAL (httpx + Bearer) |
| Quién entra | solo VPN `HUB_GRUPO2` | público (con auth) |
| `APP_ENTORNO` | DESARROLLO/PRUEBAS | PRODUCCION |

## 4. Cómo cambiar de modo (paso a paso)

### De INTRANET → INTERNET (cuando toque)

```sh
cd deploy
cp env/.env env/.env.intranet-backup     # respaldo del estado actual
# Editar env/.env con los valores INTERNET del §2
# Poner los certs reales en deploy/certs/
# docker-compose.internet.yml ya existe como override (solo cambia DOMAIN del nginx)
docker compose -f docker-compose.yml -f docker-compose.internet.yml up -d --build
```

> El override `.internet.yml` actualmente solo ajusta `DOMAIN` del nginx —
> el grueso del cambio está en `env/.env`. Si se requiere exponer más
> puertos o quitar el perfil VPN, se edita el compose.

### De INTERNET → INTRANET (volver atrás)

```sh
cp env/.env.intranet-backup env/.env     # o restaurar valores INTRANET
docker compose -f docker-compose.yml -f docker-compose.intranet.yml up -d --build
```

### Solo cambiar una variable suelta

```sh
# Editar deploy/env/.env, luego:
docker compose restart app1 app2 app3     # las apps leen env_file al arrancar
# (nginx no necesita restart si no cambia DOMAIN/HTTPS_PORT)
```

## 5. El perfil `idp` de compose (Keycloak local)

Para pruebas **sin** el IdP del campus ni internet, el override
`.intranet.yml` define un servicio `keycloak` en el perfil `idp`:

```sh
docker compose -f docker-compose.yml -f docker-compose.intranet.yml --profile idp up -d
```

- Levanta Keycloak 26 (`quay.io/keycloak/keycloak`) en `keycloak:8080`
  (interno) → publicado en **`http://10.77.2.10:8081`** del host.
- `KC_HOSTNAME=http://10.77.2.10:8081` → el `iss` de los tokens usa esa
  dirección (estable para validar `AUTH_ISSUER`).
- Admin: `http://10.77.2.10:8081/admin` (credenciales en
  `secrets/credenciales.md` §4, ajustables con `KC_ADMIN`/`KC_ADMIN_PASSWORD`).
- Puerto **8081** elegido porque `HTTP_PORT=8080` es de nginx (resuelto).
- Sirve para probar el flujo OIDC **real** (no STUB) en local antes de
  tener el del campus — ver proc. 02 Opción 3.

## 6. Errores comunes de configuración de entorno

| Síntoma | Causa | Solución |
|---|---|---|
| Login 503 `ERR_IDENTIDAD_NO_DISPONIBLE` | `APP_ENTORNO=PRODUCCION` + sin `IDENTIDAD_API_URL` (STUB apagado) | volver a `PRUEBAS`/`DESARROLLO` o configurar IdP real |
| APIs externas 503 `*_NO_DISPONIBLE` | `INTEGRACION_MODO=REAL` sin URLs/tokens | volver a `STUB` o llenar `*_API_URL`/`_TOKEN` |
| Cookies no se guardan / sesión no persiste | `APP_ENV_MODE=INTERNET` con cert autofirmado → `Secure` rechaza | `APP_ENV_MODE=INTRANET` (o cert válido) |
| `ERR_CONFIGURACION_INVALIDA` | falta una var en `config.py` | agregarla a `deploy/env/.env` |
| Cambié `.env` pero no pasa nada | no reiniciaste las apps | `docker compose restart app1 app2 app3` |
| Copié `.env.intranet` y rompí todo | la plantilla usa variables viejas | restaurar `env/.env` real (los nombres actuales son `APP_*`/`AUTH_*`) |

## 7. Regla para la defensa

Si te preguntan "¿cómo es un solo código para dos despliegues?", la
respuesta es: **mismo `docker-compose.yml` + mismo código; solo cambia
`deploy/env/.env` (y el override de compose)**. Las 3 variables
`APP_ENV_MODE`/`APP_ENTORNO`/`INTEGRACION_MODO` + las URLs del IdP y de las
APIs externas son TODO lo que diferencia internet de intranet. Puedes
mostrarlo cambiando una variable y reiniciando — el comportamiento cambia
sin tocar código.
