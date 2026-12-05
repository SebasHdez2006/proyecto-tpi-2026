# Integraciones con sistemas externos

> Estado: **Aprobado**. Documenta cómo el sistema consume APIs de otros equipos
> y cómo otros equipos consumen las nuestras, en modos **STUB** y **REAL**.

## 1. Mapa de integraciones

```mermaid
flowchart LR
    subgraph Nuestro["Nuestro sistema (carne-api)"]
        APP[FastAPI app1/2/3]
    end
    subgraph Externos["Sistemas de otros equipos"]
        CO[Colecturía<br/>solvencias + cuota]
        BI[Biblioteca<br/>multas]
        CA[Catálogos UES<br/>facultades/escuelas/carreras]
        PG2[Proceso de grado]
        IDP[IdP OIDC<br/>Keycloak local ✓<br/>campus — pendiente]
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
| Nosotros → Colecturía | INT-01 solvencia por trámite | Implementado (STUB/REAL) |
| Nosotros → Biblioteca | INT-02 multas | Implementado (STUB/REAL) |
| Nosotros → Catálogos | INT-07 adscripciones | Implementado (STUB) |
| Nosotros → IdP | INT-09 login OIDC | Keycloak local ✓ (perfil `idp`); campus pendiente de `client_id`/`secret` |
| Ellos → nosotros | INT-05 cuota, INT-08 datos académicos, INT-03 vigencia | Implementado (`ofrecidas.py`) |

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
| TLS | `verify=APP_ENTORNO==INTERNET` — en INTRANET se aceptan certs de CA interna |

## 4. Credenciales de servicio (ellos → nosotros)

Los sistemas externos que consumen **nuestras** APIs (`/estudiantes/...`,
`/carnes/.../vigencia`) se autentican con `Authorization: Bearer svc_...`.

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

## 5. Identidad OIDC — estado

| Pieza | Estado |
|---|---|
| Flujo BFF (code + PKCE + client_secret en backend) | **Implementado y probado** |
| PKCE en el frontend (`code_challenge` S256 + `state` anti-CSRF) | **Implementado** — `Login.jsx` genera verifier/challenge/state; `App.jsx` valida `state` al volver |
| `redirect_uri` en el canje del token | **Implementado** — viaja en el body de `/sesion` (el IdP lo valida contra sus URIs registradas) |
| Validación JWT por JWKS / issuer / audience | Implementado en `deps.py` (camino Bearer; la app usa cookies) |
| Sesión centralizada en Redis + revocación | Implementado |
| Mapeo `sub` → `cuentas` → titular/rol | Implementado |
| **IdP local Keycloak 26** (`perfil idp`, `http://10.77.2.100:8081`) | **Funcionando** — realm `tpi115`, cliente `carne-pwa`, usuarios `oidc.estudiante/encargado/admin` |
| IdP institucional `idp.campus.dpdns.org:8443` realm `campus` | **Pendiente del docente** — falta `client_id`/`secret`; los cambios de código ya están hechos, solo cambia `.env` |

### 5.1 IdP local (Keycloak en Docker)

Se levanta con el perfil `idp` del override intranet:

```bash
docker compose -f docker-compose.yml -f docker-compose.intranet.yml --profile idp up -d
```

- `KC_HOSTNAME=http://10.77.2.100:8081` → el `iss` de los tokens es estable.
- Puerto **8081** (8080 es nginx). Admin: credenciales en
  `secrets/credenciales.md` §4 en `http://10.77.2.100:8081/admin`.
- Realm `tpi115`, cliente confidencial `carne-pwa` (secret en `env/.env`).
- Aprovisionamiento repetible: `python scripts/oidc/keycloak_setup.py`.
- Prueba E2E del flujo: `python scripts/oidc/test_oidc_e2e.py [usuario] [clave]`.
- `sub` de cada usuario insertado en `cuentas.sub` (estudiante→titular
  `OIDCEST01`; encargado/admin sin titular, permitido por `ck_cuenta_titular`).
- **Nota**: Keycloak corre en HTTP (start-dev). El redirect authorize es una
  navegación top-level HTTPS→HTTP, permitida por los navegadores; no es
  mixed-content porque no es un fetch.

## 6. Variables de entorno relevantes

| Variable | STUB | REAL |
|---|---|---|
| `INTEGRACION_MODO` | `STUB` | `REAL` |
| `APP_ENTORNO` | `PRUEBAS`/`DESARROLLO` | `PRODUCCION` (fuerza REAL) |
| `IDENTIDAD_API_URL` | vacío | `https://idp…/realms/campus/protocol/openid-connect` |
| `AUTH_JWKS_URL` | vacío (→ HS256 dev) | `…/certs` |
| `AUTH_ISSUER` / `AUTH_AUDIENCE` | dev | issuer del realm / aud real |
| `AUTH_CLIENT_ID` / `AUTH_CLIENT_SECRET` | `carne-pwa`/`dev-secret` | `registro-g2` / secreto real |
| `COLECTURIA_API_URL` / `_TOKEN` | — | URL + token del equipo |
| `BIBLIOTECA_API_URL` / `_TOKEN` | — | URL + token del equipo |
| `CATALOGOS_API_URL` | — | URL del catálogo oficial |
| `STUBS_MAP_PATH` | `/database/stubs_map.json` | ignorado |
