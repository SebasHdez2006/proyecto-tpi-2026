# Manual de integración con los sistemas de los demás grupos

> Estado: **En curso** — INT-02 (Biblioteca, grupo 4) está implementada, pero
> permanece en STUB en el entorno activo porque el servicio devuelve 502 y los
> identificadores estudiantiles deben reconfirmarse antes de una nueva demo.
> El acceso OIDC Campus (INT-04/INT-09) ya está activo en INTERNET: el issuer
> operativo es `https://10.77.1.10:8444`, la aplicación usa `client_secret_basic`
> y hay cuatro cuentas de prueba vinculadas por `issuer + sub`. Keycloak local
> solo queda como respaldo INTRANET. La API de cuentas INT-06 todavía depende
> del contrato del grupo 1/3 y no debe confundirse con el login OIDC.
> Colecturía está habilitada en REAL por VPN y su prueba bilateral está cerrada
> para PRUEBAS. La API de cuentas de Identidad permanece en STUB hasta confirmar
> su contrato, URL, credencial y disponibilidad. El login OIDC no está en STUB.
> Catálogos está habilitado en REAL para leer la jerarquía; la migración de
> códigos de adscripción de la BD sigue pendiente. Proceso de grado debe
> confirmar el consumo de nuestras APIs ofrecidas (INT-05); no es una API que
> este sistema consuma. Explica **qué debe entregar cada grupo**,
qué contrato espera este sistema (Grupo 2 — carné institucional) campo por
campo y el procedimiento paso a paso para conectar sus sistemas reales en
lugar de los STUB.
>
> Referencias: técnica [`../tecnico/integraciones.md`](../tecnico/integraciones.md) ·
> variables [`../tecnico/variables-entorno.md`](../tecnico/variables-entorno.md) ·
> secretos [`../politicas/credenciales-secretos.md`](../politicas/credenciales-secretos.md).

**Cómo leer este manual**

- **§1** — qué tiene que entregar cada grupo (checklist de insumos).
- **§3 y §4** — contratos campo por campo. Cada tabla indica **dónde se usa el
  campo en el código** y **qué tocar si el grupo lo agrega, renombra o quita**.
  Los campos están todos documentados "por si acaso": si el contrato real del
  grupo difiere, se ajusta solo el punto indicado, nada más.
- **§5** — paso a paso de integración (runbook por fases).
- **§6–§8** — verificación, troubleshooting y reglas.

---

## 1. Qué debe entregar cada grupo

### 1.1 Matriz general

Este sistema consume APIs de otros grupos y a su vez expone APIs que ellos
consumen. La correspondencia según el diseño (documento de diseño §3.4.1.4):

| Grupo / sistema | Integraciones | Dirección | Estado del código |
|---|---|---|---|
| **1 y 3** — Identidad y Catálogos (IdP) | INT-04 login OIDC · INT-06 altas/bajas de cuentas · INT-07 catálogos | Nosotros → ellos; su `sub` identifica a las personas | Implementado (INT-06/07 con contrato supuesto) |
| 2 (este) — Carné institucional | INT-10 a INT-17 propios | — | — |
| **Colecturía** | INT-01 solvencia (consumida) · INT-03 cuota mensual (ofrecida) | Ambos sentidos | Implementado |
| **Biblioteca** (grupo 4) | INT-02 multas (consumida) · INT-08 vigencia de carné (ofrecida) | Ambos sentidos | **Cliente INT-02 en STUB temporal**; implementación REAL conservada para reactivación. INT-08 entregada y operativa. |
| **Proceso de grado** | INT-05 datos académicos (ofrecida) | Ellos → nosotros | Implementado |

> **Regla de oro**: hay **un solo código**. Toda diferencia entre STUB y REAL,
> intranet e internet, va en `deploy/env/.env` + overrides de compose
> (RNF-09, ADR-0006). Nunca se edita código para cambiar de modo.

### 1.2 Entregables del Grupo 1 y 3 — Identidad y Catálogos

Es la integración más crítica para mantener el acceso institucional y las
operaciones dependientes de Identidad. El login Campus (INT-04/09) ya está
activo; las altas/bajas de cuentas (INT-06) y la validación de adscripciones
(INT-07) siguen sujetas a sus contratos específicos.

**A. Proveedor OIDC (INT-04 / INT-09)** — estado actual y mantenimiento:

- [x] **Issuer URL** Campus: `https://10.77.1.10:8444`.
- [x] **JWKS, audience y cliente confidencial**: valores cargados en los
      `.env` privados; no copiar `client_id`, `client_secret`, URL JWKS
      privada ni `sub` a documentación versionada.
- [x] **Redirect URIs** para la URL oficial y el fallback directo, registradas
      en el cliente Campus según la configuración vigente.
- [x] **Flujo authorization code + PKCE S256**: el backend canjea con
      `client_secret_basic`.
- [x] **Claims del JWT**: `sub` (obligatorio, estable por persona), `jti`
      (recomendado, para revocación), `aud`, `iss`, `exp`. `rol`/`role` es
      **opcional**: si no lo emiten, el rol sale de nuestra tabla `cuentas`
      (fuente de verdad local). Claim `sid` opcional.
- [x] **Sin refresh token ni logout global** en el contrato actual: el cierre
      de sesión local revoca Redis, limpia cookies y el siguiente intento usa
      `prompt=login` para permitir otra cuenta.
- [x] **Datos de prueba**: una cuenta activa por rol en los archivos privados
      (`ADMINISTRADOR`, `DOCENTE`, `ENCARGADO`, `ESTUDIANTE`).

**B. API REST de cuentas (INT-06)** — contrato en §3.2:

- [ ] URL base de la API de cuentas (distinta del issuer OIDC).
- [ ] Credencial de servicio (token/API key) que **ellos nos emiten** para
      autenticarnos ante su API.
- [ ] Confirmación del contrato `POST /cuentas` (alta idempotente por
      `identificador`) y `POST /cuentas/{sub}/inactivacion` (baja), o su spec
      real si difiere — ver §3.2 para el mapa campo por campo.
- [ ] Política de `sub`: cómo lo asignan y si es estable entre ambientes.

**C. API REST de catálogos (INT-07)** — contrato en §3.3:

- [ ] URL base de la API de catálogos.
- [ ] Credencial de servicio para autenticarnos.
- [ ] Endpoints `GET /facultades`, `GET /escuelas?facultad=`,
      `GET /carreras?escuela=` **o** `?facultad=` con respuesta
      `{"items": [{"codigo","nombre"}]}` — o su spec real.
- [ ] **Los códigos oficiales de facultad** (los nombres del anexo no caben en
      `VARCHAR(20)`; la propuesta del equipo está en
      [`../anexos/catalogo_ues.json`](../anexos/catalogo_ues.json)).
- [ ] Confirmar si su catálogo tiene nivel "escuela" o es el oficial UES de
      2 niveles (facultad → carrera) — ver §3.3.1.

**D. Sincronización de `sub`**: cada `cuentas.sub` local debe coincidir con el
`sub` que emitirá su IdP. El seed prevé cargar ese mapeo con
`OIDC_CUENTAS_JSON` (ver `database/seed/seed_data_v2.py`, función
`cuentas_oidc`) o sincronizando contra su admin API.

### 1.3 Entregables de Colecturía

- [x] **URL base** de su API (accesible desde el servidor Docker por la red
      VPN; el valor exacto permanece privado).
- [x] **Credencial de servicio** (token/API key) para llamarles; permanece en
      `secrets/` y no se copia a documentación.
- [x] Confirmación del contrato `GET /solvencia` (§3.4): parámetros
      `identificador`, `rol`, `tipo_tramite` y respuesta
      `{solvente, rubros[]}`.
- [x] Los valores de `tipo_tramite` que entienden (`EMISION` / `RENOVACION`).
- [x] Ejemplos de respuesta real y titulares de prueba por rol; la prueba
      bilateral quedó cerrada para PRUEBAS el 12-dic-2026.

> El contrato y la credencial están confirmados. La URL y el token se
> mantienen solo en la configuración privada del despliegue; no deben
> pegarse en issues, capturas ni documentación versionada.

### 1.4 Entregables de Biblioteca — ✅ recibidos (dic-2026)

> La entrega histórica se conserva como referencia contractual, pero INT-02
> está en STUB en el corte actual hasta que Grupo 4 confirme disponibilidad e
> identificadores vigentes.

- [x] **URL base** `https://biblioteca.campus.dpdns.org:8443/api/v1`
      (dic-2026: migrada desde `10.77.4.10.nip.io:9443` — en modo
      `APP_ENV_MODE=INTERNET` la URL por IP falla la verificación TLS;
      el dominio del ecosistema tiene el cert wildcard válido) +
      **credencial** `svc_biblioteca_…`
      (guardada en `secrets/credenciales.md` §7b y `deploy/env/.env`).
- [x] Contrato `GET /multas` (§3.5) confirmado por ellos: `?identificador=`
      y respuesta `{solvente, multas[{concepto, monto}]}`.
- [x] TLS: su servidor usa el cert que le emitimos (`deploy/certs/
      biblioteca-grupo4.crt|key`, firmado por nuestra CA mkcert).
- [ ] IDs de prueba vigentes: `EST-001` y `EST-002` fueron los fixtures
      sintéticos de la evidencia histórica (titulares propios 1501/1502),
      pero el 11-dic-2026 la API de Biblioteca respondió 404 para esos IDs.
      Grupo 4 debe entregar/reconfirmar identificadores vigentes antes de
      volver a marcar esta integración como e2e actual.
- [x] Caso inexistente: `ST24001` sin registro en Biblioteca →
      `disponible:false` (404 → fail-closed, correcto).

### 1.5 Entregables de Proceso de grado

- Solo **consume** nuestras APIs ofrecidas (INT-05). Lo que necesitan de
  nosotros está en §1.6 — no hay contrato saliente hacia ellos.
- Pedirles: confirmar que su sistema puede llamar `GET
  /api/v1/estudiantes/{identificador}/datos-academicos` con `Bearer svc_...` y
  que el formato de respuesta de §4.2 les sirve (si no, ajustar
  `ofrecidas.datos_academicos`).

### 1.6 Lo que nosotros entregamos a los demás grupos

A **todos** los grupos que consumen nuestras APIs ofrecidas (Colecturía,
Biblioteca, Proceso de grado) hay que entregarles:

- [ ] **URL base** del sistema: `https://registro.campus.dpdns.org:8443/api/v1`
      (oficial, cert válido) o `https://10.77.2.10:9443/api/v1` (fallback VPN).
- [ ] **Su credencial `svc_<nombre>_<sufijo>`** — el procedimiento completo
      de creación/entrega/revocación está en
      [`api-keys-servicio.md`](api-keys-servicio.md); las claves las genera el
      seed en `database/secrets/service_credentials.local.txt` (gitignored).
      Va en `Authorization: Bearer <svc_...>`; nunca en la URL ni en logs.
      El seed crea `COLECTURIA_TEST`, `BIBLIOTECA_TEST` y
      `PROCESO_GRADO_TEST` (ver `seed_data_v2.py`).
- [ ] El contrato de respuesta de la(s) integración(es) que consumen — §4,
      o el documento entregable [`apis-ofrecidas.md`](apis-ofrecidas.md)
      listo para compartirles.
- [ ] Cómo revocar: `activo=false` en `clientes_servicio` (monitor CRUD) o
      reejecutar el seed (rota todas las claves).

---

## 2. El interruptor: `INTEGRACION_MODO`

| Variable | Efecto |
|---|---|
| `INTEGRACION_MODO=STUB` + `APP_ENTORNO≠PRODUCCION` | Las llamadas externas se responden localmente (fixtures / `stubs_map.json` / JWT de desarrollo). **Nada sale del sistema.** |
| `INTEGRACION_MODO=REAL` (obligatorio con `APP_ENTORNO=PRODUCCION`) | Llamadas HTTP reales con timeout 5 s; GET reintenta (`INTEGRACION_REINTENTOS_GET`), POST nunca. Si falta URL/token → `503 ERR_*_NO_DISPONIBLE`. |

Por defecto, `INTEGRACION_MODO` es **global**: al ponerlo en `REAL` se exigen
todas las URLs reales. Para habilitar integraciones gradualmente, la excepción
`INTEGRACION_MODO_REAL` activa servicios individuales. El perfil de PRUEBAS
vigente mantiene REAL para Catálogos y Colecturía; Biblioteca e
Identidad–cuentas siguen en STUB, de modo que el sistema funciona sin depender
de los proveedores que aún no están disponibles. En ambos modos, una URL o
credencial faltante hace que el endpoint REAL correspondiente falle de forma
explícita (`503`).

**Excepción — activación por servicio** (`INTEGRACION_MODO_REAL`, dic-2026):
como cada grupo publica su API en momentos distintos, una lista separada por
comas en `.env` fuerza REAL solo para esos servicios aunque el modo global
siga `STUB`:

```sh
INTEGRACION_MODO=STUB
INTEGRACION_MODO_REAL=CATALOGOS,COLECTURIA  # Biblioteca/INT-06 siguen STUB
```

Nombres válidos (los que usa `_modo_stub()` en `externals.py`): `COLECTURIA`,
`BIBLIOTECA`, `CATALOGOS`, `IDENTIDAD`. `PROCESO_GRADO` no aplica (INT-05 es
ofrecida: ellos nos consumen, no hay llamada saliente). El resto de los
servicios sigue en STUB — la activación es gradual y no exige esperar a que
estén todas las integraciones.

**Antes de cambiar a `REAL`**, comprobar que no falta nada:

```sh
python scripts/ops.py readiness --real --red   # qué variable falta y qué grupo la debe
```

`ops up` y el launcher se niegan a levantar el stack en `REAL` con variables
vacías (proc. 20 §5), y cada nodo lo advierte en su log de arranque.

Cambiar de modo = editar `deploy/env/.env` y `docker compose up -d`
(las apps leen la config al arrancar). No hay rebuild ni cambio de código —
**excepto** las `VITE_IDP_*` del frontend (§3.1), que son build args.

---

## 3. Contratos que consumimos (nosotros → ellos)

Todos los campos documentados. La columna **"dónde se usa"** indica el punto
del código que lee/escribe cada campo; la columna **"si cambia"** dice qué
tocar. Referencias: `backend/app/services/externals.py` (`externals`),
`backend/app/api/v1/routers/titulares.py` (`titulares`),
`backend/app/api/v1/routers/sesion.py` (`sesion`),
`backend/app/core/deps.py` (`deps`),
`backend/app/core/config.py` (`config`).

### 3.1 Login OIDC (INT-04 / INT-09) — implementado

El flujo BFF completo ya está construido y probado contra el Keycloak local
(perfil `idp` del compose intranet). Para conectar el IdP de los grupos 1 y 3
solo hacen falta sus datos en `.env` — **no hay cambios de código**.

**Paso A — autorización (navegador → IdP)**, en `frontend/src/views/Login.jsx`:

| Campo | Valor | Origen |
|---|---|---|
| `response_type` | `code` | fijo en el código |
| `client_id` | `VITE_IDP_CLIENT_ID` | `.env` (build arg) |
| `redirect_uri` | `VITE_IDP_REDIRECT_URI` o `location.origin` | `.env` (build arg) |
| `scope` | `openid profile` | fijo |
| `state` | aleatorio | generado en Login.jsx (anti-CSRF) |
| `code_challenge` / `code_challenge_method` | PKCE S256 | generado en Login.jsx |

**Paso B — canje (backend → IdP)**, `sesion._canjear_en_idp` →
`POST {IDENTIDAD_API_URL}/token` (form params):

| Campo enviado | Valor | Si el grupo lo cambia |
|---|---|---|
| `grant_type` | `authorization_code` | Estándar OIDC; si su IdP usa otro grant, ajustar `sesion.py` |
| `code` | el `code` del callback | Proviene del redirect del IdP |
| `code_verifier` | el generado en Login.jsx | PKCE S256 obligatorio |
| `client_id` | `AUTH_CLIENT_ID` | `.env` |
| `client_secret` | `AUTH_CLIENT_SECRET` | `.env` — nunca llega al navegador |
| `redirect_uri` | `CanjeIn.redirect_uri` o `AUTH_REDIRECT_URI` | El IdP lo valida contra sus URIs registradas |

Respuesta que leemos (`sesion.crear_sesion`):

| Campo respuesta | Dónde se usa | Si falta |
|---|---|---|
| `access_token` | Se decodifica para `sub`/`jti`; no se reenvía al front | Requerido — sin él no hay sesión |
| `refresh_token` | Cookie `carne_rt` HttpOnly | Sin él no hay renovación (`/sesion/renovar`) |
| `id_token` | Se guarda en Redis y se usa como `id_token_hint` en el logout | Opcional — sin él el logout no cierra SSO |

**Paso C — validación del JWT en cada request**, `deps._validar_jwt` +
`deps._claims_a_actor`:

| Claim | Uso | Config que lo gobierna |
|---|---|---|
| `sub` | Identifica la cuenta (`cuentas.sub`) | Debe coincidir con lo que devuelve INT-06 |
| `jti` | Revocación (`revocado:{jti}` en Redis) | Si el IdP no lo emite, se genera uno local |
| `sid` (opcional) | Atar JWT a la sesión Redis | Si falta, se usa la cookie |
| `rol` o `role` | Rol del actor; **si falta, se usa `cuentas.rol`** | `deps.py:77` ya acepta ambos nombres |
| `aud` | Validado contra | `AUTH_AUDIENCE` |
| `iss` | Validado contra | `AUTH_ISSUER` (si se configura) |
| `exp` | Expiración | `AUTH_ACCESS_TTL_MIN` es solo la sesión local |

**Paso D — logout**, `sesion.cerrar_sesion` →
`GET {AUTH_ISSUER}/protocol/openid-connect/logout` con `client_id`,
`id_token_hint` y `post_logout_redirect_uri` (opcionales). Si su IdP usa otra
ruta de logout, ajustar la URL hardcodeada en `sesion.py` (~línea 169).

**Variables `.env` del backend** (`deploy/env/.env`):

| Variable | Qué pedir al grupo |
|---|---|
| `AUTH_ISSUER` | Issuer del realm OIDC |
| `AUTH_JWKS_URL` | URL de claves públicas (`…/certs`) — puede ser la URL interna en docker |
| `AUTH_AUDIENCE` | `aud` esperado (`carne-api`) |
| `AUTH_CLIENT_ID` / `AUTH_CLIENT_SECRET` | Cliente confidencial registrado para esta app |
| `AUTH_REDIRECT_URI` | Redirect registrada (vacío = el frontend envía `location.origin`) |
| `IDENTIDAD_API_URL` | Base OIDC para el canje `code`→`token` (la ruta que contiene `/token`) |

**Variables del frontend** — ojo, son **dos `.env` distintos**:

- `AUTH_*`/`IDENTIDAD_*`/`CATALOGOS_*`/`*_API_*` van en `deploy/env/.env`
  (env_file de los contenedores app; ver `env/.env.example`).
- `VITE_IDP_*` van en **`deploy/.env`** (raíz de compose): son variables de
  **interpolación** `${VITE_*}` de docker-compose, build args del nginx
  (líneas 8–10 del yml; plantilla en `deploy/.env.example`). Requieren
  `docker compose up -d --build` porque van horneadas en la imagen.

| Variable | Valor |
|---|---|
| `VITE_IDP_AUTHORIZE_URL` | URL `/authorize` completa del IdP |
| `VITE_IDP_CLIENT_ID` | Mismo `client_id` (es público por naturaleza) |
| `VITE_IDP_REDIRECT_URI` | Redirect del frontend (vacío = `location.origin` dinámico) |

Si el IdP de los grupos 1 y 3 no está listo, el **Keycloak local** (perfil
`idp`) hace las veces de IdP real mientras tanto:

```bash
docker compose -f docker-compose.yml -f docker-compose.intranet.yml --profile idp up -d
python scripts/oidc/keycloak_setup.py     # realm tpi115 + cliente carne-pwa + usuarios
python scripts/oidc/test_oidc_e2e.py      # prueba E2E del flujo
```

### 3.2 API de cuentas (INT-06) — implementada, contrato supuesto

Cuando el Encargado crea un titular (`POST /api/v1/titulares`) o lo inactiva
(`POST /api/v1/titulares/{id}/inactivacion`), este sistema llama a la API de
cuentas del sistema de identidad. Es lo que permite que la persona **cree su
login** en el IdP de los grupos 1 y 3.

**Llamada 1 — alta de cuenta**, `externals.crear_cuenta_identidad`,
invocada desde `titulares.crear_titular` (~línea 102):

`POST {IDENTIDAD_CUENTAS_API_URL}/cuentas`

| Campo body | Valor que enviamos | Origen del dato | Si el grupo lo cambia |
|---|---|---|---|
| `identificador` | `titulares.identificador` | Columna del titular recién insertado | Renombrar la clave del JSON en `externals.py` (~línea 254) |
| `nombre` | `titulares.nombre_completo` | Columna `nombre_completo` | Ídem |
| `correo` | `titulares.correo` | Columna `correo` (puede ser `null`) | Ídem; si lo requieren obligatorio, validar en `TitularIn` |
| `rol` | `TitularIn.tipo` | `ESTUDIANTE`/`DOCENTE`/`EMPLEADO` | Si su API usa otros valores de rol, mapear en la llamada (~línea 104 de titulares) |

Respuesta que leemos (`externals.py` ~línea 258):

| Campo respuesta | Uso | Si difiere |
|---|---|---|
| `sub` | Se guarda en `cuentas.sub`; es la llave que casa con el JWT del IdP | Aceptamos también `id` como fallback; otro nombre → ajustar el `data.get(...)` |
| (ausente) | → `503 ERR_IDENTIDAD_NO_DISPONIBLE` | — |

**Llamada 2 — baja de cuenta**, `externals.inactivar_cuenta_identidad`,
invocada desde `titulares.inactivar_titular` (~línea 197):

`POST {IDENTIDAD_CUENTAS_API_URL}/cuentas/{sub}/inactivacion` — sin cuerpo;
`{sub}` = `cuentas.sub` del titular (URL-encoded con `quote`).

| Elemento | Detalle | Si difiere |
|---|---|---|
| Path param `sub` | El `sub` devuelto en el alta | Si su API usa otro identificador (email, id interno), cambiar lo que se pasa en `titulares.py:197` |
| Código HTTP | `2xx` = ok; `409` con `{"sub"}` = "ya existe" (idempotente) | Si usan otro código para "ya inactiva", ajustar `_post` en `externals.py` |
| Body | Ninguno | Si requieren motivo/actor, agregarlo al dict de `_post` |

**Transversal INT-06**: `Authorization: Bearer <IDENTIDAD_API_TOKEN>` +
`X-Request-Id` (cabecera `_headers`, `externals.py` ~línea 56). Timeout 5 s
(`INTEGRACION_TIMEOUT_MS`); **POST nunca reintenta**.

**Semántica de fallo implementada**:

- Alta remota falla → **rollback total**: no queda titular ni cuenta local
  (EF-05) y el usuario recibe `503 ERR_IDENTIDAD_NO_DISPONIBLE`.
- Baja remota falla → la inactivación **local se conserva** (somos la fuente
  de verdad del expediente) y el evento `CUENTA_INACTIVACION_FALLIDA` queda
  en `bitacora_auditoria` con `resultado=ERROR` para reconciliación manual.
- En STUB no hay llamada remota: el `sub` es determinista
  (`stub_<identificador>`) y la cuenta local se crea igual — el flujo completo
  es ejercitable sin IdP.

**Variables**: `IDENTIDAD_CUENTAS_API_URL` (base REST de cuentas),
`IDENTIDAD_API_TOKEN` (credencial de servicio que **ellos nos entregan**).

### 3.3 Catálogos de adscripción (INT-07) — implementada, contrato de 2 niveles

Las facultades y carreras se **validan contra la API del grupo** en modo REAL
(RN-24: la API guarda códigos, nunca el catálogo). La decisión de integración
es mantener el contrato canónico UES de dos niveles, `facultad → carrera`.
`escuela_codigo` permanece nullable solo para leer y limpiar datos históricos;
las altas y ediciones nuevas no lo aceptan. Tres funciones
en `externals.py`:

- `catalogos()` (~línea 162) — proxy para la PWA: devuelve el JSON del grupo
  tal cual (`{"items": [...]}`).
- `_codigos_catalogo()` (~línea 188) — pide el mismo endpoint pero devuelve
  solo el set de códigos en mayúsculas para validar.
- `validar_adscripcion()` (~línea 215) — la lógica jerárquica que llama
  `_validar_adscripcion` en `titulares.py` (~línea 77), usada al **crear**
  (~línea 93) y **editar** (~línea 163) titulares.

**Endpoints que llamamos** (todos `GET`, `Authorization: Bearer
<CATALOGOS_API_TOKEN>` + `X-Request-Id`):

| Llamada | Cuándo | Respuesta esperada |
|---|---|---|
| `GET {CATALOGOS_API_URL}/facultades` | Listar facultades / validar facultad | `{"items": [{"codigo": "FIA", "nombre": "..."}]}` |
| `GET {CATALOGOS_API_URL}/carreras?facultad=FIA` | Listar/validar carreras directamente bajo facultad | ídem |
| `GET {CATALOGOS_API_URL}/escuelas?facultad=FIA` | Compatibilidad de lectura para proveedores antiguos | No se usa para altas nuevas |

**Campos de cada item** que leemos:

| Campo item | Uso | Si difiere |
|---|---|---|
| `codigo` | Validación (`_codigos_catalogo` línea ~212: `it.get("codigo")`) y la PWA lo guarda en `titulares.*_codigo` | Si usan otra clave (`code`, `id`), cambiar el `it.get("codigo")` en `externals.py` |
| `nombre` | Solo descriptivo en el listado para formularios | Si falta, la PWA muestra el código |
| `grado`, `modalidad` | **No se leen** — disponibles en `catalogo_ues.json` por si la API los expone en el futuro | Para usarlos habría que ampliar `_items_stub`/`catalogos` y el frontend |

**Endpoint propio que lo expone a la PWA**:
`GET /api/v1/catalogos/adscripciones` (`titulares.catalogos_adscripciones`):

| Query param | Devuelve | Si el catálogo es 2 niveles |
|---|---|---|
| (ninguno) | Facultades | Igual |
| `?facultad=FIA` | Compatibilidad para escuelas | Devuelve `[]`; no se usa en el flujo canónico |
| `?carreras=true&facultad=FIA` | Carreras de la facultad | **Modo correcto y único para la PWA** |

**Semántica de validación** (`validar_adscripcion`):

- STUB: solo exige que la facultad exista en el fixture del seed (no hay
  jerarquía real que validar).
- REAL: facultad debe existir en `/facultades` y la carrera se valida
  **directamente bajo la facultad** (`?facultad=`). El adaptador conserva
  compatibilidad interna con proveedores antiguos de tres niveles, pero la
  aplicación ya no genera ni acepta escuelas.
- API no responde → `503 ERR_CATALOGOS_NO_DISPONIBLE` (EF-12).
- Código inexistente → `422 ERR_ADSCRIPCION_INVALIDA` (RN-24).

#### 3.3.1 El catálogo oficial real (anexo del docente)

El docente compartió [`../anexos/catalogo_ues_completo.xlsx`](../anexos/catalogo_ues_completo.xlsx)
(planilla con 470 planes de estudio, 17k materias y 24k requisitos, extraída
de `academica.ues.edu.sv` el 2026-11-21). Del anexo se derivó
[`../anexos/catalogo_ues.json`](../anexos/catalogo_ues.json): **12 facultades
y 428 códigos de carrera** deduplicados — es el formato de referencia para
que el grupo de catálogos construya su API.

Hechos del catálogo real que **condicionan el contrato**:

1. **No existe nivel "escuela"**: la jerarquía oficial es
   *facultad → carrera/plan*. Nuestro `titulares.escuela_codigo` quedará
   `NULL` en la práctica (sigue existiendo por compatibilidad del esquema).
2. **Los códigos deben caber en `VARCHAR(20)`**: las columnas
   `facultad_codigo`/`escuela_codigo`/`carrera_codigo` son `String(20)`. El
   anexo solo trae el **nombre** de la facultad — los códigos propuestos en
   el JSON (`FIA`, `MED`, `FMO`…) son **propuesta del equipo**; el grupo de
   catálogos debe publicar los definitivos y, si difieren, se migran los
   códigos en `titulares`.
3. **El código de carrera no es único global**: `I00515`
   (Ing. de Sistemas Informáticos) se ofrece en 4 facultades — por eso la
   validación siempre es bajo su facultad (ya implementado).
4. **Una carrera tiene varios planes** (años/modalidades): p.ej. Ing. de
   Sistemas Informáticos en FIA tiene `I00515`/`I00516`/`I10515`/`I10515EL`.
   El JSON incluye **todos** los códigos válidos; si el grupo prefiere un
   código canónico por carrera, el endpoint puede devolver solo ese — ambas
   opciones validan.
5. **Los datos semilla ya se generan con el catálogo de dos niveles**: los
   estudiantes usan una pareja facultad/carrera válida y el personal solo
   facultad. Para una base histórica aún cargada con `FING`/`ISC`/`EISI`, usar
   el normalizador seguro (primero dry-run):
   `python scripts/catalogos/normalizar_seed_dos_niveles.py`. Solo si la BD es
   sintética y descartable, aplicar en `PRUEBAS`/`DESARROLLO` con
   `--apply --confirmar-reasignacion`; no es una tabla de equivalencias real.

`materias`/`requisitos` del anexo quedan como referencia para datos
académicos futuros (no forman parte de INT-07).

### 3.4 Solvencia Colecturía (INT-01) — implementada

`externals.solvencia_colecturia` (~línea 130). Llamada GET:

`GET {COLECTURIA_API_URL}/solvencia?identificador=…&rol=…&tipo_tramite=…`

| Campo | Valor que enviamos | Origen | Si difiere |
|---|---|---|---|
| `identificador` | `titulares.identificador` | Del titular evaluado | — |
| `rol` | `titulares.tipo` | `ESTUDIANTE`/`DOCENTE`/`EMPLEADO` | Si su API usa otros valores, mapear en la llamada |
| `tipo_tramite` | `"EMISION"` o `"RENOVACION"` | `titulares.elegibilidad` (~línea 260): `RENOVACION` si ya tiene carné EMITIDO, si no `EMISION` | Si usan otros literales (ej. `EMISION_CARNE`), cambiar las dos cadenas en `titulares.py` |

Respuesta que leemos (se propaga tal cual a la PWA envuelta en
`{"disponible": true, ...}` por `_externo`):

| Campo respuesta | Uso | Si difiere |
|---|---|---|
| `solvente` | La PWA muestra solvencia/alertas | Renombrar en el frontend o mapear en `externals` |
| `rubros[].concepto` | Texto del rubro adeudado | — |
| `rubros[].monto` | Monto del rubro | — |

Errores: timeout/caída/JSON inválido → `503 ERR_COLECTURIA_NO_DISPONIBLE`
(equivalente al escenario `timeout` del stub). En la pantalla de elegibilidad
un 503 se muestra como `disponible: false`, no tumba la vista (RN-08).

### 3.5 Multas Biblioteca (INT-02) — cliente implementado; STUB activo temporalmente

`externals.multas_biblioteca` (~línea 256). Llamada GET — la configuración
REAL conservada apunta a `https://biblioteca.campus.dpdns.org:8443/api/v1`
(grupo 4), pero no está activa en el entorno actual;
la URL directa `https://10.77.4.10:9443/api/v1` se conserva solo como
referencia histórica porque falla la verificación TLS en modo INTERNET. La
evidencia funcional de diciembre de 2026 se conserva en
[`docs/evidencias/int02_grupo4_e2e_20261209.md`](../evidencias/int02_grupo4_e2e_20261209.md),
pero sus identificadores sintéticos deben reconfirmarse.

La URL configurada es
`https://biblioteca.campus.dpdns.org:8443/api/v1` (mismo backend vía proxy):

`GET {BIBLIOTECA_API_URL}/multas?identificador=…`

| Campo | Valor | Si difiere |
|---|---|---|
| `identificador` | `titulares.identificador` | — |

Respuesta:

| Campo respuesta | Uso | Si difiere |
|---|---|---|
| `solvente` | Ídem INT-01 | Ídem |
| `multas[].concepto` | Texto de la multa | — |
| `multas[].monto` | Monto | — |

Mismo manejo de errores que INT-01 (`ERR_BIBLIOTECA_NO_DISPONIBLE`).

**Contrato confirmado por Biblioteca (dic-2026)** — la forma de la respuesta
y el manejo fail-closed constan en la evidencia histórica; los siguientes
resultados no deben tratarse como una prueba vigente:

- `GET /multas?identificador=EST-001` → `200 {"solvente":true,"multas":[]}`
- `GET /multas?identificador=EST-002` → `200 {"solvente":false,"multas":[{"concepto":"Retraso en devolución (2 día(s))","monto":12.5}]}`
- Identificador inexistente → `404 {"error_code":"STUDENT_NOT_FOUND"}`.
  **Decisión de contrato**: "sin registro" NO equivale a solvente — un 200
  con `solvente:true` exige que Biblioteca haya encontrado al usuario y
  confirmado cero multas. Nuestro adaptador propaga el 404 como
  `503 ERR_BIBLIOTECA_NO_DISPONIBLE` (**fail-closed**: no se puede verificar
  → no se aprueba la emisión), que es el comportamiento deseado.

---

## 4. APIs que ofrecemos (ellos → nosotros)

Estos grupos consumen **nuestras** APIs con credenciales `svc_...` (ver §1.6).
El código está en `backend/app/api/v1/routers/ofrecidas.py`; la autenticación
en `deps.servicio_actual` (~línea 120): `Authorization: Bearer <svc_...>` se
verifica con Argon2id contra `clientes_servicio.credencial_hash`.

### 4.1 Cuota mensual (INT-03) — Colecturía

`GET /api/v1/estudiantes/{identificador}/cuota-mensual`

| Elemento | Detalle | Si el consumidor lo necesita distinto |
|---|---|---|
| Path `{identificador}` | `titulares.identificador` | — |
| Auth | `Bearer svc_<nombre>_<sufijo>` | Su nombre queda en bitácora (`actor.servicio_nombre`) |
| Respuesta `identificador` | Eco del identificador | — |
| Respuesta `cuota_mensual` | `datos_academicos.cuota_mensual` (float) | Si necesitan más campos de `datos_academicos`, agregarlos al dict de retorno (~línea 34) |
| Respuesta `calidad` | `ESTUDIANTE`/`EGRESADO`/`GRADUADO` | — |
| Respuesta `cum` | `datos_academicos.cum` o `null` | — |
| Errores | `404` sin titular · `422 ERR_DATOS_ACADEMICOS_INCOMPLETOS` sin datos · `401/403` sin credencial válida | — |

### 4.2 Datos académicos (INT-05) — Proceso de grado

`GET /api/v1/estudiantes/{identificador}/datos-academicos`

| Campo respuesta | Origen | Si difiere |
|---|---|---|
| `identificador` | Eco | — |
| `calidad` | `datos_academicos.calidad` | — |
| `cum` | `datos_academicos.cum` o `null` | — |
| `carrera_finalizada` | `datos_academicos.carrera_finalizada` (bool) | Si necesitan más campos (promedio por periodo, materias, etc.), ampliar `DatosAcademicos` en el modelo + este retorno |

Mismos errores que INT-03.

### 4.3 Vigencia de carné (INT-08) — Biblioteca

> **Estado dic-2026**: entregada al grupo 4 (URL oficial
> `https://registro.campus.dpdns.org:8443/api/v1`, fallback
> `https://10.77.2.10:9443/api/v1`, credencial `svc_biblioteca_test_…`,
> carné de prueba `EM26001`). Verificada en vivo: responde `vigente:true`
> para `EM26001`. Detalle en `secrets/credenciales.md` §7b.

`GET /api/v1/carnes/{codigo}/vigencia`

| Campo | Origen | Si difiere |
|---|---|---|
| Path `{codigo}` | `carnes.codigo` (el código impreso/QR del carné) | — |
| `codigo` | Eco | — |
| `estado` | `EMITIDO`/`ANULADO`/etc. | Si su lógica de "vigente" difiere, revisar `vigente` |
| `fecha_emision` | `carnes.fecha_emision` (date) | — |
| `fecha_vencimiento` | `carnes.fecha_vencimiento` (date) | — |
| `vigente` | `estado == "EMITIDO" && fecha_vencimiento >= hoy` (misma regla que `/verificacion` autenticado, RN-16) | Si su lógica de "vigente" difiere (ej. solo EMITIDO), cambiar la expresión (~línea 68) |

### 4.4 Credenciales de servicio (`svc_*`)

| Aspecto | Detalle | Dónde tocar si cambia |
|---|---|---|
| Formato | `svc_<nombre>_<sufijo_aleatorio>` | `seed_data_v2.py` (SERVICIOS + `CLAVE_SERVICIO`) |
| Almacenamiento | Solo hash Argon2id en `clientes_servicio.credencial_hash`; el claro solo en `database/secrets/service_credentials.local.txt` | Nunca en código ni docs |
| Validación | `deps.servicio_actual` itera clientes activos y verifica con `PasswordHasher.verify` | Agregar un nuevo servicio = fila en `clientes_servicio` + entregar su `svc_` |
| Revocación | `activo=false` en `clientes_servicio` | Monitor CRUD / proc. 16 |
| Nombres seed | `COLECTURIA_TEST`, `BIBLIOTECA_TEST`, `PROCESO_GRADO_TEST` (+ `servicio_revocado_test` inactivo, para pruebas) | Renombrar en `SERVICIOS` del seed si se quiere otro nombre |

---

## 5. Paso a paso de integración (runbook)

Repetir **por cada sistema externo**. Las fases 1–4 son independientes: se
puede integrar en cualquier orden, siempre en modo STUB hasta tener todo.

### Fase 0 — Preparación

1. Verificar que el stack STUB funciona: `python scripts/ops.py smoke` en verde.
   Ensayar el modo REAL sin depender de nadie: `python scripts/ops.py integracion ensayo`
   (mock interno de los sistemas externos, proc. 20 §5).
2. Tener a mano `secrets/credenciales.md` (gitignored) para anotar cada
   entrega: URL, token, fecha, contacto.
3. Tener este manual abierto en §3/§4 — es la lista de lo que hay que pedir.

### Fase 1 — Identidad OIDC (Grupo 1 y 3)

1. **Si cambia el IdP**, coordinar con el grupo 1/3 la lista A de §1.2 y
   actualizar únicamente los archivos privados: issuer, JWKS, audience,
   cliente confidencial, redirect URIs y claims.
2. **Mantener en `secrets/credenciales.md`** los valores privados; nunca
   copiarlos a este manual ni a otro archivo versionado.
3. **Llenar `deploy/env/.env`** (backend):
   ```
   AUTH_ISSUER=https://10.77.1.10:8444
   AUTH_JWKS_URL=<valor privado configurado>
   AUTH_AUDIENCE=<valor privado configurado>
   AUTH_CLIENT_ID=<valor privado configurado>
   AUTH_CLIENT_SECRET=<secreto que nos dieron>
   AUTH_REDIRECT_URI=            # vacío = location.origin
   IDENTIDAD_API_URL=https://10.77.1.10:8444/oidc
   ```
   > `IDENTIDAD_API_URL` es la **base que contiene `/token`**: el backend hace
   > `POST {IDENTIDAD_API_URL}/token`. Para Keycloak es
   > `…/protocol/openid-connect`; para otro IdP, la ruta equivalente.
4. **Llenar las `VITE_IDP_*`** en **`deploy/.env`** (el de interpolación de
   compose, NO `env/.env` — ese es el env_file de los contenedores):
   ```
   VITE_IDP_AUTHORIZE_URL=<valor privado configurado>
   VITE_IDP_CLIENT_ID=<valor privado configurado>
   VITE_IDP_REDIRECT_URI=        # vacío = location.origin
   ```
5. **Levantar con rebuild del frontend** (los `VITE_*` van horneados):
   ```bash
   cd deploy && docker compose up -d --build
   ```
6. **Verificar**: login real desde la PWA → `GET /api/v1/sesion/actual` debe
   responder con la cuenta vinculada; logout debe limpiar la sesión local y
   permitir reintentar con el mismo u otro correo mediante `prompt=login`.
7. **Sincronizar `sub`s**: si sus `sub` no coinciden con `cuentas.sub`
   sembrados, cargar el mapeo con `OIDC_CUENTAS_JSON` al re-sembrar, o crear
   las cuentas por el flujo INT-06 (que ya las registra con el `sub` real).

### Fase 2 — Cuentas en el IdP (INT-06, Grupo 1 y 3)

1. **Pedir** lista B de §1.2: URL base de la API de cuentas + token de
   servicio + confirmación del contrato §3.2.
2. **Anotar** en `secrets/credenciales.md`.
3. **Llenar `.env`**:
   ```
   IDENTIDAD_CUENTAS_API_URL=https://idp.campus…/api/cuentas   # base que contiene /cuentas
   IDENTIDAD_API_TOKEN=<token que nos dieron>
   ```
   > `IDENTIDAD_CUENTAS_API_URL` es la base que contiene `/cuentas`: el código
   > hace `POST {base}/cuentas` y `POST {base}/cuentas/{sub}/inactivacion`.
4. **Reiniciar**: `docker compose up -d` (sin rebuild).
5. **Verificar**: crear un titular de prueba como Encargado (§6) → la cuenta
   debe aparecer en su sistema de identidad con el `sub` devuelto; luego
   inactivarlo → la cuenta debe quedar inactiva allá también.
6. **Si su contrato difiere**: ajustar `externals.crear_cuenta_identidad` /
   `inactivar_cuenta_identidad` según la tabla "si difiere" de §3.2 y
   actualizar este manual.

### Fase 3 — Catálogos (INT-07, Grupo 1 y 3)

1. **Pedir** lista C de §1.2: URL base + token + endpoints §3.3 + códigos
   oficiales de facultad.
2. **Anotar** en `secrets/credenciales.md`.
3. **Usar el nivel oficial UES de 2 niveles**: la PWA usa
   `GET /api/v1/catalogos/adscripciones?facultad=X&carreras=true` y no envía
   `escuela_codigo`.
4. **Llenar `.env`**:
   ```
   CATALOGOS_API_URL=https://catalogos.campus…/api    # base que contiene /facultades
   CATALOGOS_API_TOKEN=<token que nos dieron>
   ```
5. **Reiniciar**: `docker compose up -d`.
6. **Verificar**: `GET /api/v1/catalogos/adscripciones` debe devolver las
   facultades reales; crear un titular con una facultad/carrera reales debe
   pasar la validación (422 solo si el código no existe).
7. **Normalizar una base histórica**, si aplica: ejecutar primero
   `python scripts/catalogos/normalizar_seed_dos_niveles.py` y revisar el
   resultado. Solo para una BD sintética descartable, repetir en
   `PRUEBAS`/`DESARROLLO` con `--apply --confirmar-reasignacion`. El script
   valida la pareja contra `docs/anexos/catalogo_ues.json` y elimina escuelas
   heredadas; no sustituye una tabla de equivalencias institucional.
8. **Si su contrato difiere**: ajustar `catalogos()`/`_codigos_catalogo()`/
   `validar_adscripcion()` según §3.3 y actualizar este manual.

### Fase 4 — Colecturía y Biblioteca (INT-01/02)

> **Corte 12-dic-2026:** INT-01/INT-03 ya está cerrado para PRUEBAS y se
> verifica con `SA24006` (ESTUDIANTE) y `RR24028` (DOCENTE). INT-02 conserva
> cliente y contrato, pero permanece STUB; sus pasos de reactivación son
> pendientes de Grupo 4.

1. Para **Colecturía**, conservar los datos privados ya entregados y no
   solicitar una nueva credencial salvo que Grupo 5 la rote.
2. **Confirmar** la configuración privada; no copiar el token a este manual
   ni a capturas.
3. **Llenar `.env`**:
   ```
   COLECTURIA_API_URL=https://colecturia.campus…/api
   COLECTURIA_API_TOKEN=<token>
   INTEGRACION_MODO_REAL=CATALOGOS,COLECTURIA  # corte operativo actual (§2)
   ```
   > La URL de Colecturía es la base que contiene `/solvencia`. Biblioteca
   > no se activa en este corte; su URL y token se conservan para una futura
   > reactivación cuando Grupo 4 confirme disponibilidad.
4. **Reiniciar**: `docker compose up -d`.
5. **Verificar**: `GET /api/v1/titulares/{id}/elegibilidad` (como Encargado)
   y `GET /api/v1/mi-solvencia` (como titular) deben mostrar la solvencia
   real; `disponible: false` indica que el sistema no respondió. El corte
   actual fue probado con `SA24006` y `RR24028`, en `EMISION` y `RENOVACION`.
6. **Si su contrato difiere**: ajustar `solvencia_colecturia()` /
   `multas_biblioteca()` según §3.4/§3.5.
7. **Reactivar Biblioteca** solo después de que Grupo 4 confirme un endpoint
   disponible, identificadores vigentes y una prueba bilateral; entonces se
   agrega `BIBLIOTECA` a `INTEGRACION_MODO_REAL` y se repite la auditoría.

### Fase 5 — Entregar nuestras APIs a los grupos (INT-03/05/08)

1. **Generar/verificar credenciales**: las 3 estándar las crea el seed
   (`svc_<nombre>_<sufijo>` en `database/secrets/service_credentials.local.txt`).
   Para credenciales extra o de producción seguir
   [`api-keys-servicio.md`](api-keys-servicio.md) (vías monitor/SQL).
2. **Entregar a cada grupo**: URL base (§1.6), su `svc_...`, el documento
   [`apis-ofrecidas.md`](apis-ofrecidas.md) (contrato listo para compartir) y
   un identificador/código de prueba.
3. **Verificar desde su lado**: ellos llaman con `Bearer svc_...`; nosotros
   registramos cada consulta en `bitacora_auditoria`
   (`CUOTA_CONSULTADA`, `DATOS_ACADEMICOS_CONSULTADOS`, `VIGENCIA_CONSULTADA`)
   con `servicio_nombre`.
4. **Probar revocación**: `activo=false` en `clientes_servicio` → su token
   debe empezar a dar `401 ERR_CREDENCIAL_SERVICIO_INVALIDA`.

### Fase 6 — Paso a producción

1. `INTEGRACION_MODO=REAL` en `deploy/env/.env` (obligatorio con
   `APP_ENTORNO=PRODUCCION`).
2. `docker compose up -d` (+ `--build` si cambiaron `VITE_*`).
3. Correr §6 completo (`python scripts/ops.py integracion check --escrituras`)
   + el caso negativo de §5.7 de cada sistema.
4. Documentar en `docs/procedimientos/` la ejecución del normalizador solo si
   se partió de una BD sintética descartable; para datos institucionales usar
   una tabla de equivalencias aprobada.

---

## 6. Verificación

**Automatizada** — ejecuta todo este apartado y deja un informe en `reportes/`
para enviar al grupo correspondiente:

```sh
python scripts/ops.py integracion ofrecidas    # INT-03/05/08: cada svc_*, sin credencial, inválida, revocada, 404
python scripts/ops.py integracion check --activas --identificador SA24006  # ESTUDIANTE; Colecturía REAL
python scripts/ops.py integracion check --activas --identificador RR24028  # DOCENTE; Colecturía REAL
python scripts/ops.py integracion check --escrituras   # auditoría exhaustiva REAL; crea e inactiva TPI115CHK01
```

El modo `--activas` es el adecuado para la operación diaria: respeta
`INTEGRACION_MODO_REAL` y no convierte temporalmente los servicios STUB a REAL.
El modo sin `--activas` audita el corte global y solo debe ejecutarse cuando
todos los grupos hayan entregado sus contratos; `--escrituras` además modifica
el sistema de Identidad.

`--identificador` permite cambiar el fixture de INT-01/INT-02. Para
Colecturía, el verificador resuelve el rol desde la base local (`Titular.tipo`)
para no enviar siempre `ESTUDIANTE`; si se necesita una prueba externa sin
registro local, puede usarse el override privado `SONDA_ROL`. Debe usarse
únicamente con un identificador vigente confirmado por el grupo
correspondiente; no sustituye la migración de códigos de adscripción.

> **Base histórica con códigos antiguos.** El seed actual ya produce códigos
> del catálogo UES de dos niveles. Si una base existente conserva `FING`,
> `ISC`, `EISI` u otros datos previos, ejecutar el dry-run de
> `scripts/catalogos/normalizar_seed_dos_niveles.py` y revisar el resultado
> antes de aplicar en PRUEBAS/DESARROLLO. No usar ese normalizador para datos
> institucionales reales sin una tabla de equivalencias aprobada.

Manual, con el stack arriba (`https://localhost:9443` o `https://10.77.2.10:9443`):

```bash
# --- INT-07 catálogos (proxy a la API del grupo) ---
curl -k -b cookies.txt "https://localhost:9443/api/v1/catalogos/adscripciones"
curl -k -b cookies.txt "https://localhost:9443/api/v1/catalogos/adscripciones?facultad=FIA"
curl -k -b cookies.txt "https://localhost:9443/api/v1/catalogos/adscripciones?facultad=FIA&carreras=true"

# --- INT-06 alta/baja: crear un titular de prueba como Encargado ---
curl -k -b cookies_admin.txt -X POST "https://localhost:9443/api/v1/titulares" \
  -H 'Content-Type: application/json' \
  -d '{"identificador":"PRUEBA01","tipo":"ESTUDIANTE","nombre_completo":"Prueba Integración",
       "facultad_codigo":"FIA","carrera_codigo":"I00515","tipo_carta":"NUEVO_INGRESO",
       "carta_referencia":"TEST"}'
# → 201 y en la BD: titulares + datos_academicos + cuentas (sub devuelto por el IdP)

# --- INT-01/02 solvencia y multas (vista del titular) ---
curl -k -b cookies.txt "https://localhost:9443/api/v1/mi-solvencia"
curl -k -b cookies_admin.txt "https://localhost:9443/api/v1/titulares/1/elegibilidad"

# --- INT-03/05/08 ofrecidas (Bearer svc_...) ---
SVC=$(grep '^colecturia_test=' database/secrets/service_credentials.local.txt | cut -d= -f2)
curl -k -H "Authorization: Bearer $SVC" \
  "https://localhost:9443/api/v1/estudiantes/ST24001/cuota-mensual"
SVC2=$(grep '^proceso_grado_test=' database/secrets/service_credentials.local.txt | cut -d= -f2)
curl -k -H "Authorization: Bearer $SVC2" \
  "https://localhost:9443/api/v1/estudiantes/ST24001/datos-academicos"
SVC3=$(grep '^biblioteca_test=' database/secrets/service_credentials.local.txt | cut -d= -f2)
curl -k -H "Authorization: Bearer $SVC3" \
  "https://localhost:9443/api/v1/carnes/<CODIGO_CARNE>/vigencia"

# --- Caso negativo: API caída o token malo → 503/401 esperado ---

# --- Regresión completa en STUB ---
bash tests/e2e/smoke_e2e.sh
```

---

## 7. Troubleshooting

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| `503 ERR_IDENTIDAD_NO_DISPONIBLE` al crear titular | `IDENTIDAD_CUENTAS_API_URL`/`_TOKEN` vacíos en REAL, o el IdP no responde | Verificar URL/token en `.env`; el titular **no** quedó creado (rollback) — reintentar tras corregir |
| `422 ERR_ADSCRIPCION_INVALIDA` con código válido | El catálogo del grupo no tiene ese código, o jerarquía incorrecta | Probar `GET /catalogos/adscripciones?facultad=…` para ver qué devuelve su API; pedirles que publiquen los códigos oficiales |
| `503 ERR_CATALOGOS_NO_DISPONIBLE` | Catálogos caído o sin `CATALOGOS_API_TOKEN` | Ídem; en STUB no aplica |
| Login OIDC falla tras cambio de `.env` | `VITE_IDP_*` son **build args**: falta `--build` del frontend | `docker compose up -d --build` |
| `sub` del IdP no coincide con `cuentas.sub` | El grupo emite subs distintos a los sembrados | Sincronizar `cuentas.sub` (`OIDC_CUENTAS_JSON` en el seed) o pedirles el mapeo |
| baja de cuenta no llega al IdP | `CUENTA_INACTIVACION_FALLIDA` en `/api/v1/bitacora` | La baja local ya se aplicó; reconciliar a mano o reintentar la inactivación |
| Todo da 503 tras pasar a REAL | Alguna `*_API_URL` quedó vacía | Con `INTEGRACION_MODO=REAL` global se exigen **todas**; para integración gradual usar `INTEGRACION_MODO_REAL=<servicios>` (§2) |
| `401 ERR_CREDENCIAL_SERVICIO_INVALIDA` a un grupo | `svc_` mal copiada, revocada, o seed re-ejecutado (rota claves) | Verificar en `service_credentials.local.txt` y `clientes_servicio.activo` |
| `vigente: true` en carné vencido | Corregido: INT-08 ahora usa la misma regla que `/verificacion` (`EMITIDO` + `fecha_vencimiento >= hoy`) | Si persiste, el backend corre código viejo — rebuild/redeploy |

---

## 8. Lo que no se hace

- No versionar secretos ni URLs con tokens (política de credenciales).
- No usar `INTEGRACION_MODO=STUB` con `APP_ENTORNO=PRODUCCION` — el código lo
  rechaza y responde 503.
- No pedir a los grupos que "se adapten" sin revisar el contrato: las rutas
  son **supuestas**; si su API difiere, se ajusta `externals.py` / `ofrecidas.py`
  (un solo lugar por integración) y se actualiza la tabla "si difiere" de
  este manual.
- No crear cuentas de servicio en `clientes_servicio` para llamar **a** los
  grupos: esa tabla es para los que **nos** llaman (sentido inverso). Las
  credenciales salientes (`*_API_TOKEN`, `IDENTIDAD_API_TOKEN`,
  `CATALOGOS_API_TOKEN`) viven solo en `.env`.
- No quitar campos "por si acaso" del contrato: si el grupo entrega un campo
  de más, se documenta en la tabla y se decide si se usa o se ignora — el
  código tolera campos extra en respuestas JSON.
