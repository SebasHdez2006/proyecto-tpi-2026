# Procedimiento 05 — Cómo se trabaja en INTRANET e INTERNET

> Caso: entender la diferencia entre los dos modos de despliegue, qué está
> activo hoy, y cómo cambiar de uno a otro. La regla rectora del proyecto:
> **un solo código, dos despliegues** — nada en el código depende del
> entorno; todo cambia por `.env` y overrides de compose.
>
> **✅ ESTADO (dic-2026): modo `INTERNET`+`PRUEBAS` ACTIVO** — la app corre
> tras el proxy reverso del ecosistema en
> `https://registro.campus.dpdns.org:8443/` (verificado e2e: login OIDC,
> cookies `Secure`, sesión distribuida — ver
> `docs/evidencias/internet_e2e_20261209.md`). La config INTRANET quedó
> respaldada en `deploy/env/.env.intranet-backup`. Ojo: el alcance sigue
> siendo la VPN — el proxy y las IPs `10.77.x.x` son privados; lo que
> cambió es la configuración de la app (cookies Secure + verify TLS), no
> la exposición a internet público.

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
    subgraph intranet["INTRANET — respaldo"]
        I1["VPN 10.77.2.10<br/>HTTPS :9443 directo"]
        I2["cert interno (autofirmado/mkcert)"]
        I3["IdP: Keycloak local :8081"]
        I4["APP_ENV_MODE=INTRANET<br/>APP_ENTORNO=DESARROLLO/PRUEBAS<br/>INTEGRACION_MODO=STUB"]
    end
    subgraph internet["INTERNET — ACTIVO (PRUEBAS, dic-2026)"]
        N1["registro.campus.dpdns.org:8443<br/>proxy ecosistema → :9443"]
        N2["cert Let's Encrypt *.campus.dpdns.org"]
        N3["IdP: Campus OIDC activo<br/>CA Campus en navegador"]
        N4["APP_ENV_MODE=INTERNET<br/>APP_ENTORNO=PRUEBAS<br/>STUB + CATALOGOS/COLECTURIA REAL"]
    end
    intranet -.->|"mismo código,<br/>solo cambian .env + compose"| internet
```

## 1. Modo INTRANET (respaldo — era el activo hasta dic-2026)

**Contexto**: la app corre en la VPN del aula (`10.77.2.10`), dentro de la
red del campus. Config actual respaldada en `deploy/env/.env.intranet-backup`
(así estaba antes del cambio a INTERNET).

### Config INTRANET (respaldo en `env/.env.intranet-backup`)

```ini
APP_ENV_MODE=INTRANET
APP_ENTORNO=DESARROLLO          # o PRUEBAS para la defensa
INTEGRACION_MODO=STUB
INTEGRACION_MODO_REAL=CATALOGOS,COLECTURIA   # INT-07 e INT-01 reales; resto sigue en STUB
BIBLIOTECA_API_URL=https://10.77.4.10:9443/api/v1
IDENTIDAD_API_URL=http://keycloak:8080/realms/tpi115/protocol/openid-connect
AUTH_JWKS_URL=http://keycloak:8080/realms/tpi115/protocol/openid-connect/certs
AUTH_ISSUER=http://10.77.2.10:8081/realms/tpi115   # = KC_HOSTNAME del IdP local
```

> El IdP de este respaldo es el **Keycloak local** (perfil `idp`, `:8081`).
> No se utiliza para el acceso oficial INTERNET, que apunta al IdP Campus
> configurado en `10.77.1.10:8444/oidc`.

### Qué implica INTRANET en el código

| Comportamiento | Valor en INTRANET |
|---|---|
| Cookies `Secure` | **OFF** (`secure = APP_ENV_MODE=="INTERNET"`) — en la VPN el canal ya es cifrado por la VPN y el cert es autofirmado |
| Verificación TLS saliente (`httpx verify`) | `verify = APP_ENV_MODE=="INTERNET"` → **False**: acepta certs de CA interna (step-ca) sin quejarse |
| Cert esperado | CA interna o autofirmado (mkcert/local) |
| IdP esperado | Keycloak propio del campus (o el del perfil `idp` local) |

## 2. Modo INTERNET (ACTIVO en `PRUEBAS` — dic-2026)

**Contexto real**: la ruta pública `https://registro.campus.dpdns.org:8443/`
la sirve el **proxy reverso del ecosistema** (Caddy en `10.77.0.3`) que
termina TLS con el wildcard Let's Encrypt `*.campus.dpdns.org` y reenvía a
nuestro nginx `10.77.2.10:9443`. No expusimos dominio propio ni cert propio:
el TLS válido lo pone el proxy. El alcance sigue siendo la VPN (IPs
privadas `10.77.x.x`).

### Config INTERNET activa (`deploy/env/.env`)

```ini
APP_ENV_MODE=INTERNET           # cookies Secure ON; verify TLS saliente ON
APP_ENTORNO=PRUEBAS             # STUB permitido; PRODUCCION sigue pendiente
APP_FQDN=registro.campus.dpdns.org
INTEGRACION_MODO=STUB
INTEGRACION_MODO_REAL=CATALOGOS,COLECTURIA
# Colecturía REAL: URL y token están configurados en privado; no copiarlos aquí.
BIBLIOTECA_API_URL=https://biblioteca.campus.dpdns.org:8443/api/v1
                                # (la URL por IP 10.77.4.10:9443 falla verify TLS)
CORS_ALLOWED_ORIGINS=https://registro.campus.dpdns.org:8443,...
AUTH_ISSUER=https://10.77.1.10:8444
IDENTIDAD_API_URL=https://10.77.1.10:8444/oidc
# La CA Campus se monta en /run/certs/campus-ca.crt en app1/2/3.
```

### Qué falta para INTERNET completo (`PRODUCCION` + `REAL`)

| Pieza | Estado |
|---|---|
| Cookies `Secure` + verify TLS | ✅ activo (`APP_ENV_MODE=INTERNET`) |
| Cert público válido | ✅ lo pone el proxy (`*.campus.dpdns.org`) |
| IdP OIDC Campus | ✅ activo; cuatro cuentas locales vinculadas por `issuer + sub` |
| Colecturía (INT-01) | ✅ REAL por VPN; contrato y prueba bilateral cerrados para PRUEBAS |
| Identidad-cuentas (INT-06) | ⏳ STUB; falta contrato de altas/bajas |
| Catálogos (INT-07) | ⚠️ cliente REAL activo y jerarquía consultable; los códigos de adscripción actuales de la BD no coinciden con el catálogo oficial y requieren migración |
| Proceso de grado (INT-05) | ✅ API ofrecida por nosotros; falta que el grupo consumidor confirme la integración |
| Biblioteca (INT-02) | ⚠️ cliente REAL conservado, pero STUB activo; la evidencia `EST-001`/`EST-002` es histórica |

### Qué cambia en INTERNET

| Comportamiento | Valor en INTERNET |
|---|---|
| Cookies `Secure` | **ON** — solo viajan por HTTPS |
| Verificación TLS saliente | **ON** (`verify=True`) — valida certificados confiables por el sistema |
| Cert del acceso oficial | Let's Encrypt `*.campus.dpdns.org`, terminado por el proxy `10.77.0.3`; nginx conserva su cert interno para el acceso directo |
| IdP | Externo o el del campus vía internet |
| STUB | **Prohibido** — `APP_ENTORNO=PRODUCCION` lo desactiva; sin APIs reales → 503 |

## 3. Tabla comparativa de comportamiento

| Aspecto | INTRANET (respaldo) | INTERNET (activo, PRUEBAS) | INTERNET completo (pendiente) |
|---|---|---|---|
| URL | `https://10.77.2.10:9443` | `https://registro.campus.dpdns.org:8443/` (vía proxy) | misma ruta pública |
| Cert | autofirmado / mkcert / CA interna | Let's Encrypt `*.campus.dpdns.org` (lo pone el proxy) | igual |
| Login | OIDC Keycloak local (`:8081`) | OIDC Campus (`10.77.1.10:8444`) | OIDC Campus publicado |
| Cookies `Secure` | off | **on** | on |
| TLS saliente verify | off (CA interna) | **on** | on |
| Colecturía/Biblioteca | STUB + Colecturía REAL por VPN | STUB + Colecturía REAL por VPN | todo REAL |
| Quién entra | malla VPN `10.77.0.0/16` | malla VPN `10.77.0.0/16` (el proxy es IP privada) | requiere NAT/DNS público del docente además de autenticación |
| `APP_ENTORNO` | DESARROLLO/PRUEBAS | PRUEBAS | PRODUCCION |

## 4. Cómo cambiar de modo (paso a paso)

### De INTRANET → INTERNET (ya ejecutado dic-2026)

```sh
cd deploy
cp env/.env env/.env.intranet-backup     # respaldo (ya existe)
# Editar env/.env: APP_ENV_MODE=INTERNET, APP_ENTORNO=PRUEBAS,
# APP_FQDN=registro.campus.dpdns.org, BIBLIOTECA_API_URL por dominio campus,
# CORS_ALLOWED_ORIGINS con la URL pública
docker compose up -d app1 app2 app3      # recrear apps (leen env_file)
# El IdP activo es Campus: validar con el responsable del IdP las redirect URIs
# oficiales/fallback y conservar la vinculación privada de cuentas por issuer+sub.
# No actualizar el realm Keycloak local para resolver un fallo del entorno INTERNET.
```

> No hizo falta `docker-compose.internet.yml` ni certs propios: el proxy
> del ecosistema ya termina TLS y enruta por nombre. El override
> `.internet.yml` sigue existiendo para un despliegue con dominio propio.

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
