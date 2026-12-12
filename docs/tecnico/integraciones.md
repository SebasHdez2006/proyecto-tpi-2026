# Integraciones con sistemas externos

> Estado: **Aprobado**. Documenta cómo el sistema consume APIs de otros equipos
> y cómo otros equipos consumen las nuestras, en modos **STUB** y **REAL**.

> **Estado operativo (12-dic-2026):** `APP_ENV_MODE=INTERNET` +
> `APP_ENTORNO=PRUEBAS`, `INTEGRACION_MODO=STUB` con
> `INTEGRACION_MODO_REAL=CATALOGOS,COLECTURIA`. Catálogos y Colecturía usan
> contratos REAL disponibles; Biblioteca e Identidad–cuentas permanecen en
> STUB hasta que sus servicios estén listos. La configuración REAL de
> Biblioteca se conserva fuera del modo activo para reactivarla después de
> confirmar contrato, credenciales, TLS y un identificador de prueba. La ruta directa
> por IP de grupo 4 no es la ruta vigente en modo INTERNET por la
> validación TLS.

> **Última verificación:** Grupo 5 corrigió la asociación de los identificadores
> de demo. Desde `app1`, `SA24006` como `ESTUDIANTE` y `RR24028` como `DOCENTE`
> devuelven HTTP 200, solvente, tanto para `EMISION` como para `RENOVACION`.
> La sonda de conformidad detecta el rol desde la BD local desde el commit
> `e1434db`; antes enviaba `ESTUDIANTE` para cualquier identificador y podía
> producir un falso HTTP 400 al probar docentes.

## 1. Mapa de integraciones

```mermaid
flowchart LR
    subgraph Nuestro["Nuestro sistema (carne-api)"]
        APP[FastAPI app1/2/3]
    end
    subgraph Externos["Sistemas de otros equipos"]
        CO[Colecturía<br/>solvencias + cuota]
        BI[Biblioteca<br/>multas]
        CA[Catálogos UES<br/>facultades/carreras]
        PG2[Proceso de grado]
        IDP[IdP OIDC Campus<br/>activo · CA Campus]
    end
    APP -->|INT-01 GET /solvencia| CO
    APP -->|INT-02 GET /multas| BI
    APP -->|INT-07 GET /facultades…| CA
    APP -.->|pendiente| PG2
    APP -.->|INT-09 OIDC| IDP
    CO -.->|ofrecidas: cuota-mensual| APP
    BI -.->|ofrecidas: datos-academicos| APP
    PG2 -.->|ofrecidas: vigencia| APP
```

| Dirección | Integración | Estado |
|---|---|---|
| Nosotros → Colecturía | INT-01 solvencia por trámite | REAL verificado para `SA24006` y `RR24028`; STUB disponible para escenarios |
| Nosotros → Biblioteca | INT-02 multas | Implementado; STUB activo; cliente REAL conservado, pendiente de disponibilidad y asociación estudiantil |
| Nosotros → Identidad | INT-06 altas/bajas de cuentas | Implementado (`externals.py`, contrato supuesto hasta que los grupos 1 y 3 confirmen) |
| Nosotros → Catálogos | INT-07 adscripciones | Implementado; cliente REAL activo con contrato canónico UES de dos niveles |
| Nosotros → IdP | INT-09 login OIDC | Campus activo; cuatro cuentas locales vinculadas por `issuer + sub` |
| Ellos → nosotros | INT-03 cuota, INT-05 datos académicos, INT-08 vigencia | Implementado (`ofrecidas.py`) |

## 2. Modo STUB — `INTEGRACION_MODO=STUB`

Cuando `INTEGRACION_MODO=STUB` **y** `APP_ENTORNO≠PRODUCCION`, las
integraciones se responden localmente sin llamar a ninguna API real.

### 2.1 `stubs_map.json` — escenarios deterministas

Archivo: [`database/stubs/stubs_map.json`](../../database/stubs/stubs_map.json) (montado en
los contenedores en `/database/stubs_map.json`, recargado por mtime).

```json
{
  "escenarios": {
    "solvente": "pago al día",
    "deuda_matricula": "adeuda matrícula ($10)",
    "deuda_mensualidad": "adeuda mensualidad(es)",
    "multa_pendiente": "multa biblioteca ($5)",
    "timeout": "el stub no responde (simula servicio caído)"
  },
  "stubs": {
    "ST24075": {"colecturia": "deuda_matricula", "biblioteca": "sin_multa"},
    "ST24076": {"colecturia": "deuda_mensualidad", "biblioteca": "sin_multa"},
    "ST24077": {"colecturia": "solvente", "biblioteca": "multa_pendiente"},
    "ST24078": {"colecturia": "timeout", "biblioteca": "sin_multa"}
  }
}
```

- Todo titular **no listado** responde `solvente` + `sin_multa` por defecto.
- El archivo lo **regenera el seed** (`seed_data_v2.py`) — no editar a mano.
- Como se monta como volumen y se lee por mtime, se puede regenerar sin
  rebuild ni restart de los contenedores.

### 2.2 STUB del IdP (login)

Si `IDENTIDAD_API_URL` está vacío y el modo es STUB, `POST /sesion` acepta
el **identificador como `code`** (`estudiante_test`, `ST24001`, …), firma un
JWT HS256 de desarrollo con `AUTH_CLIENT_SECRET` y sigue el flujo real
(sesión Redis, cookies, RBAC). Ver [`seguridad.md`](seguridad.md).

> **Regla dura**: STUB está prohibido en `APP_ENTORNO=PRODUCCION` — el código
> lo fuerza (`_modo_stub()` devuelve False y los endpoints de servicios
> devuelven 503 si falta configuración real).

## 3. Modo REAL — `INTEGRACION_MODO=REAL`

[`services/externals.py`](../../backend/app/services/externals.py):

| Aspecto | Comportamiento |
|---|---|
| Cliente | `httpx.AsyncClient` por llamada |
| Timeout | `INTEGRACION_TIMEOUT_MS` (5000 ms por defecto) |
| Reintentos | Solo GET: `INTEGRACION_REINTENTOS_GET` (2) → hasta 3 intentos; **POST nunca reintenta** (no idempotente) |
| Auth saliente | `Authorization: Bearer <*_API_TOKEN>` por sistema |
| Errores | HTTP≠200 o timeout → `ERR_<SISTEMA>_NO_DISPONIBLE` (503) |
| TLS | `verify=APP_ENV_MODE==INTERNET` — en el modo activo (INTERNET) se verifica contra CAs públicas; INTRANET (respaldo) acepta certs de CA interna |

## 4. Contratos consumidos del sistema de identidad y catálogos (grupos 1 y 3)

Rutas y formatos **supuestos** hasta que cada grupo confirme su contrato
(§3.4.1.4 del documento de diseño). Implementados en
[`services/externals.py`](../../backend/app/services/externals.py):

| INT | Llamada | Request → Response (supuesto) | Auth saliente |
|---|---|---|---|
| INT-06 alta | `POST {IDENTIDAD_CUENTAS_API_URL}/cuentas` | `{identificador, nombre, correo, rol}` → `{sub}` (o `id`) | `Bearer IDENTIDAD_API_TOKEN` |
| INT-06 baja | `POST {IDENTIDAD_CUENTAS_API_URL}/cuentas/{sub}/inactivacion` | sin cuerpo → 2xx/204 | `Bearer IDENTIDAD_API_TOKEN` |
| INT-07 | `GET {CATALOGOS_API_URL}/facultades` · `GET /carreras?facultad=` | → `{"items":[{"codigo","nombre"}]}` | `Bearer CATALOGOS_API_TOKEN` |
| INT-07 (compatibilidad) | `GET /escuelas?facultad=` · `GET /carreras?escuela=` | Solo para proveedores antiguos de tres niveles; la PWA no los usa | `Bearer CATALOGOS_API_TOKEN` |

Reglas implementadas:

- **INT-06 es idempotente por `identificador`** (clave externa): un reintento
  tras un fallo de commit local debe devolver el `sub` ya creado, no duplicar
  (C-06). En STUB el `sub` es determinista (`stub_<identificador>`).
- Si el IdP no responde o rechaza el alta → `503 ERR_IDENTIDAD_NO_DISPONIBLE`
  y **no queda titular huérfano** (rollback por no-commit, EF-05).
- Si la baja remota falla → la inactivación local se conserva (fuente de
  verdad) y la desincronización queda en bitácora `CUENTA_INACTIVACION_FALLIDA`
  con `resultado=ERROR` para reconciliación.
- **INT-07 en REAL valida la jerarquía** facultad → carrera del catálogo
  oficial UES (el anexo no tiene nivel escuela). El adaptador aún puede leer
  un proveedor antiguo de tres niveles; en STUB solo exige que la facultad
  exista en el fixture.
- Toda llamada saliente lleva `X-Request-Id` del request original
  (`services/request_ctx.py`, lo fija el middleware y lo propaga también al
  canje OIDC del login/renovación).
- POST nunca reintenta; GET reintenta `INTEGRACION_REINTENTOS_GET` veces.

## 5. Credenciales de servicio (ellos → nosotros)

Los sistemas externos que consumen **nuestras** APIs (`/estudiantes/...`,
`/carnes/.../vigencia` y, para Biblioteca, `/carnes/.../verificacion`) se
autentican con `Authorization: Bearer svc_...`.

- Cada `clientes_servicio` guarda solo el **hash Argon2id** de la clave.
- El seed genera claves con sufijo aleatorio: `svc_<nombre>_<sufijo>` y las
  escribe en claro **solo** en
  [`database/secrets/service_credentials.local.txt`](../../database/secrets/service_credentials.local.txt)
  (gitignored).
- Las claves completas **no van en el repo** — están en
  `database/secrets/service_credentials.local.txt` (gitignored), formato
  `nombre=svc_<nombre>_<sufijo>`:

| Servicio | Variable en el archivo |
|---|---|
| Colecturía | `colecturia_test` |
| Biblioteca | `biblioteca_test` |
| Proceso de grado | `proceso_grado_test` |
| Revocado (prueba 401) | `servicio_revocado_test` |

- **Rotación**: reejecutar el seed (nuevo sufijo) o regenerar el hash con
  `hash_credencial()` en `seed_data_v2.py`.
- `SERVICE_API_KEY` en `.env` es un fallback de desarrollo si la tabla está
  vacía.

## 6. Identidad OIDC — estado

| Pieza | Estado |
|---|---|
| Flujo BFF (code + PKCE + client_secret en backend) | **Implementado y probado** |
| PKCE en el frontend (`code_challenge` S256 + `state` anti-CSRF) | **Implementado** — `Login.jsx` genera verifier/challenge/state; `App.jsx` valida `state` al volver |
| `redirect_uri` en el canje del token | **Implementado** — viaja en el body de `/sesion` (el IdP lo valida contra sus URIs registradas) |
| Validación JWT por JWKS / issuer / audience | Implementado en `deps.py` (camino Bearer; la app usa cookies) |
| Sesión centralizada en Redis + revocación | Implementado |
| Mapeo `sub` → `cuentas` → titular/rol | Implementado |
| IdP OIDC Campus (`https://10.77.1.10:8444/oidc`) | **Activo** — validación JWKS/issuer/audience/nonce y cliente confidencial en backend; cuatro cuentas locales vinculadas |
| Keycloak local (`perfil idp`, `http://10.77.2.10:8081`) | **Respaldo INTRANET** — realm `tpi115` para desarrollo y contingencia; no es el login oficial INTERNET |

### 6.1 IdP Campus (despliegue oficial)

- El navegador se redirige a `https://10.77.1.10:8444/oidc/authorize`.
- El backend canjea el código en `/token` con `client_secret_basic` y valida
  la firma RS256 mediante JWKS, `issuer`, `audience`, expiración y `nonce`.
- La cuenta local se resuelve por `issuer + sub`; el rol del token debe
  coincidir con el rol local y la cuenta debe estar activa.
- La CA `deploy/certs/campus-ca.crt` se monta en `/run/certs/campus-ca.crt`
  en los tres nodos. Los secretos y `sub` permanecen fuera de la
  documentación versionada.
- Campus no ofrece refresh token ni logout global. `AUTH_REFRESH_ENABLED`
  queda apagado; `/sesion/cierre` revoca la sesión Redis y elimina cookies.
  Para cambiar de cuenta el siguiente inicio añade `prompt=login`.

### 6.2 IdP local (Keycloak en Docker, respaldo INTRANET)

Se levanta con el perfil `idp` del override intranet:

```bash
docker compose -f docker-compose.yml -f docker-compose.intranet.yml --profile idp up -d
```

- `KC_HOSTNAME=http://10.77.2.10:8081` → el `iss` de los tokens es estable.
- Puerto **8081** (8080 es nginx). Admin: credenciales en
  `secrets/credenciales.md` §4 en `http://10.77.2.10:8081/admin`.
- Realm `tpi115`, cliente confidencial `carne-pwa` (secret en `env/.env`).
- Aprovisionamiento repetible: `python scripts/oidc/keycloak_setup.py`.
- Prueba E2E del flujo: `python scripts/oidc/test_oidc_e2e.py [usuario] [clave]`.
- Los usuarios de este realm son datos de desarrollo y no representan las
  cuentas Campus activas del despliegue INTERNET.
- **Nota**: Keycloak corre en HTTP (start-dev). El redirect authorize es una
  navegación top-level HTTPS→HTTP, permitida por los navegadores; no es
  mixed-content porque no es un fetch.

## 7. Variables de entorno relevantes

| Variable | STUB | REAL |
|---|---|---|
| `INTEGRACION_MODO` | `STUB` | `REAL` |
| `APP_ENTORNO` | `PRUEBAS`/`DESARROLLO` | `PRODUCCION` (fuerza REAL) |
| `IDENTIDAD_API_URL` | vacío | `https://10.77.1.10:8444/oidc` en el despliegue Campus |
| `IDENTIDAD_CUENTAS_API_URL` / `IDENTIDAD_API_TOKEN` | vacíos (sub `stub_*`) | URL + Bearer del equipo de identidad (INT-06) |
| `AUTH_JWKS_URL` | vacío (→ HS256 dev) | `…/certs` |
| `AUTH_ISSUER` / `AUTH_AUDIENCE` | dev | issuer del realm / aud real |
| `AUTH_CLIENT_ID` / `AUTH_CLIENT_SECRET` | `carne-pwa`/`dev-secret` | `registro-g2` / secreto real |
| `COLECTURIA_API_URL` / `_TOKEN` | — | URL + token del equipo |
| `BIBLIOTECA_API_URL` / `_TOKEN` | — | URL + token del equipo |
| `CATALOGOS_API_URL` / `CATALOGOS_API_TOKEN` | — | URL + Bearer del catálogo oficial (INT-07) |
| `STUBS_MAP_PATH` | `/database/stubs_map.json` | ignorado |
