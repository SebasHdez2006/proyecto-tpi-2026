# Pruebas

> Estado: **Aprobado**. Documenta todas las suites de prueba del proyecto:
> qué cubren, cómo ejecutarlas y qué demuestran.
>
> **Guías por rol**: devs → [`pruebas/devs-pruebas.md`](../pruebas/devs-pruebas.md) ·
> QA → [`pruebas/qa-ejecucion.md`](../pruebas/qa-ejecucion.md) ·
> testers → [`pruebas/testers-casos.md`](../pruebas/testers-casos.md).

## 1. Mapa de pruebas

```mermaid
flowchart TB
    subgraph Unitarias["tests/unit — capa de datos (pytest)"]
        ST11[ST-11 titulares]
        ST12[ST-12 datos académicos]
        ST13[ST-13 franjas y citas]
        ST14[ST-14 fotografías]
        ST15[ST-15 carnés y cartas]
        ST16[ST-16 cuentas y bitácora]
        ST17[ST-17 seed y frontera]
    end
    subgraph Manual["tests/e2e — E2E humo (bash)"]
        SMK[smoke_e2e.sh<br/>flujo API completo]
    end
    subgraph Carga["tests/load — rendimiento (k6)"]
        NODES[nodes.js<br/>distribución balanceo]
        PNF[pnf01_concurrencia.js<br/>30 VUs, cupo atómico]
    end
    subgraph UI["tests/ui — frontend (runner local + Playwright)"]
        CONTR[contraste.mjs<br/>44 pares WCAG]
        E2E[e2e-vistas.func.js<br/>13 vistas × 3 roles]
        AXE[axe-vistas / axe-movil<br/>0 violaciones]
        NAV[nav-movil.func.js<br/>barra inferior + Más]
    end
    subgraph VPN["Prueba entre grupos (VPN)"]
        G2[G2 despliega en 10.77.2.10]
        OTROS[Otros grupos consumen la API]
    end
    Unitarias -->|DDL: CHECKs, triggers, FK, privilegios| PG[(PostgreSQL)]
    Manual -->|HTTP real| APP[App :8001]
    Carga -->|HTTP masivo| NG[Nginx :443]
    G2 --> OTROS
```

| Tipo | Herramienta | Qué prueba | Requiere |
|---|---|---|---|
| Unitarias de datos | pytest + psycopg | Restricciones DDL, triggers, privilegios | Postgres migrado + sembrado |
| Humo E2E | bash + curl | Flujo API completo (sesión→trámites) | stack dev en :8001 |
| Carga | k6 | Balanceo y concurrencia de cupos | stack + tokens de carga |
| Suites ST | pytest + httpx | Datasets DS-XX.n del diseño §3.6.2 contra la API real | stack arriba + seed |
| PNF | bash + curl + docker | Tolerancia a fallos y revocación distribuida | stack arriba |
| Contraste UI | node (`contraste.mjs`) | Pares de color WCAG 2.x en ambos temas | `frontend/dist` no hace falta |
| E2E/axe UI | `node tests/ui/run.mjs` o Playwright MCP (`*.func.js`) | Vistas, navegación móvil, accesibilidad axe | runner local inicia Vite preview en :4173; MCP requiere preview disponible |
| Inter-grupos | manual por VPN | Consumo real de la API desde otro equipo | VPN conectada |

## 2. Suites unitarias de capa de datos (`tests/unit/`)

Ejercitan el **DDL directamente** (`schema_v2.sql`): CHECKs, triggers, llaves
únicas, FK y el mínimo privilegio de `app_user`. **No** prueban la API HTTP
(eso lo hace el smoke). Cada test corre en su propia transacción con
ROLLBACK → el seed nunca se contamina.

```sh
# Con la base migrada y sembrada (ver ../manuales/despliegue.md)
TEST_DATABASE_URL=postgresql://app_user:***@localhost:5432/tpi115 \
TEST_MIGRADOR_DATABASE_URL=postgresql://tpi115:***@localhost:5432/tpi115 \
python -m pytest tests/unit -v
```

| Suite | Cobertura | Ejemplos de datasets negativos |
|---|---|---|
| `test_st11_titulares.py` | Dominio de `titulares`, adscripción, tipo↔carta | tipo inválido, facultad/carrera incoherente, carta incorrecta |
| `test_st12_datos_academicos.py` | 1:1 con titulares, solo estudiantes, valores | calidad fuera de CHECK, CUM fuera de rango, titular inexistente |
| `test_st13_franjas_citas.py` | Franjas con cupo, citas, una sola confirmada | franja duplicada, cupo excedido, estado inválido, FK rota |
| `test_st14_fotografias.py` | Fotos, una activa por titular, archivo cascade | formato inválido, segunda activa, checksum malo, FK rota |
| `test_st15_carnes_cartas.py` | Carnés (un emitido/titular, código único), cartas snapshot | código duplicado, dos emitidos, carta con datos inválidos |
| `test_st16_cuentas_bitacora.py` | Roles, sub único, clientes_servicio, bitácora append-only, privilegios | rol inválido, sub duplicado, `app_user` sin DDL ni gestión de servicios |
| `test_st17_seed_frontera.py` | El seed genera exactamente lo esperado (fronteras) | titulares/cuentas/datos/franjas/citas/carnes/fotos en escenarios fijos |

Helpers en `conftest.py`: `mk_titular`, `mk_cuenta`, `expect_pg_error`
(exige un SQLSTATE concreto vía SAVEPOINT).

## 3. Smoke E2E (`tests/e2e/smoke_e2e.sh`)

Script bash que recorre el flujo real contra el stack dev
(`docker-compose.dev.yml`, app1 en `:8001`). Cubre: salud, sesión STUB,
RBAC de titulares, CRUD de titular, adscripciones, contacto propio, citas,
fotos, carné, carta y bitácora.

```sh
# Levantar el entorno dev (publica app1 en :8001)
docker compose -f deploy/docker-compose.yml -f deploy/docker-compose.dev.yml up -d --build
# Sembrar si hace falta
python database/seed/seed_data_v2.py   # con APP_ENTORNO=PRUEBAS
# Ejecutar
bash tests/e2e/smoke_e2e.sh    # BASE=http://localhost:8001/api/v1 por defecto
```

Imprime `ok`/`XX` por chequeo y un resumen `PASS/FAIL`.

### Pruebas OIDC y cierre de sesión

El contrato Campus se cubre sin guardar credenciales ni `sub` en el repo:

```sh
pytest -q tests/api/test_campus_contract.py
pytest -q tests/api/test_api.py -k "sesion_cierre or sesion_stub"
cd frontend && npm test -- --run
```

Estas pruebas comprueban el endpoint Campus, `client_secret_basic`, la
validación de state/nonce/PKCE, `prompt=login`, limpieza de
`carne_oidc_tx`, `Cache-Control: no-store` y la revocación de la sesión local.
La prueba interactiva con cuentas Campus debe ejecutarse manualmente desde un
navegador que confíe en `deploy/certs/campus-ca.crt`; los correos, `sub` y
secretos se mantienen en `secrets/`.

### Pruebas OIDC contra el Keycloak local de respaldo (`scripts/`)

Contra el stack INTRANET (`--profile idp`, Keycloak en `:8081`, app en `:9443`).
Simulan el navegador completo (authorize → login → canje → sesión):

```sh
# Login E2E de un usuario OIDC (rol según la cuenta en `cuentas`)
OIDC_TEST_USER=oidc.estudiante OIDC_TEST_PASS=<clave> \
    python scripts/oidc/test_oidc_e2e.py

# Logout E2E: cierra sesión app + sesión SSO del IdP y verifica que se puede
# entrar con OTRO usuario en la misma sesión de navegador
OIDC_TEST_USER=oidc.estudiante OIDC_TEST_PASS=<c1> \
OIDC_TEST_USER2=oidc.encargado OIDC_TEST_PASS2=<c2> \
    python scripts/oidc/test_oidc_logout.py
```

Las claves del respaldo están en `secrets/credenciales.md` §4 (gitignored —
nunca en el repo). Este flujo no valida el proveedor Campus activo.

## 4. Pruebas de carga (`tests/load/`)

### `nodes.js` — distribución del balanceo

```sh
k6 run -e BASE_URL=https://localhost:9443 tests/load/nodes.js
```

10 VUs × 30 s sobre `GET /api/v1/info`; métrica `hits_app1/2/3` → demuestra
que nginx reparte round-robin.

### `pnf01_concurrencia.js` — PNF-01 (RNF-03, RN-15)

```sh
# Requiere tests/load/tokens.json con tokens de las 40 cuentas de carga
k6 run -e BASE_URL=https://localhost:9443 \
       -e FRANJA_LLENA_ID=67 -e FRANJA_CON_CUPO_ID=68 \
       tests/load/pnf01_concurrencia.js
```

- **Escenario A `carrera_cupo`**: los VUs disputan el último cupo →
  exactamente `cupo_restante` respuestas 201, el resto 409 `ERR_SIN_CUPO`
  (prueba que el `UPDATE` de cupos es atómico, sin sobreventa).
- **Escenario B `mixto`**: 30 VUs × 5 min de lecturas + escrituras.
- Umbral: ≥95 % lecturas ≤2 s, 0 % pérdida de escrituras confirmadas.

## 5. Pruebas de UI (`tests/ui/`)

Del rediseño UI/UX: contraste de tokens y E2E/axe con API mockeada.

```sh
node tests/ui/contraste.mjs     # 44 casos WCAG — debe pasar siempre
node tests/ui/run.mjs           # runner local: Playwright + Vite preview + axe
```

Los `*.func.js` son funciones `(page) => {...}` compartidas por el runner local
y `browser_run_code_unsafe` (MCP Playwright) — **requieren contexto con
`serviceWorkers: 'block'`** o el SW intercepta los mocks de `/api/*`:

| Archivo | Cubre |
|---|---|
| `e2e-vistas.func.js` | 13 vistas en 3 roles; cita, revisión de fotos, previews, bitácora |
| `axe-vistas.func.js` | axe-core desktop (login + estudiante) — 0 violaciones |
| `nav-movil.func.js` | Barra inferior + panel "Más" + `/ui` en 390px |
| `axe-movil.func.js` | axe en móvil (inicio, sheet, catálogo) — 0 violaciones |
| `capturas-manual.func.js` | Regenera `docs/img/*.png` del manual de usuario |

## 6. Prueba entre grupos por VPN

La guía de la UES pide que **otros grupos consuman la API** del grupo 2:

1. El equipo del coordinador mantiene el stack arriba en la VPN
   (`https://registro.campus.dpdns.org:8443` oficial, o fallback
   `https://10.77.2.10:9443`).
2. Otro grupo, conectado a `HUB_GRUPO2` o con ruta a `10.77.2.x`, ejecuta:
   - `GET /api/v1/info` → verifica que responde y rota nodos.
   - `GET /api/v1/health` → redis+postgres ok.
   - `POST /api/v1/sesion` con un código STUB → obtiene cookies.
   - `GET /api/v1/estudiantes/{id}/cuota-mensual` con su `svc_...` → datos.
3. Evidencia: capturas de `node_id` rotando + respuestas 200/201.

## 7. Verificación rápida (sin suites)

```sh
curl -k https://localhost:9443/api/v1/info     # node_id rota app1/2/3
curl -k https://localhost:9443/api/v1/health   # {"status":"ok"}
curl -s -o /dev/null -w '%{redirect_url}' http://localhost:8080/  # -> :9443
```

## 8. Suites de aceptación ST-01..ST-10 (`tests/st/`)

Las suites de la etapa 3 ejecutan los **datasets DS-XX.n** del diseño
(`docs/curso/etapas/diseño_y_pruebas_informe_final.md` §3.6.2) contra el
stack real: pytest + httpx dentro de un contenedor efímero de la imagen
`app1` (misma red Docker: llega a `app1:8000`, `postgres:5432` y
`redis:6379` sin publicar puertos ni instalar dependencias en el host).

```sh
python scripts/ops.py st              # todas las suites (prepara + corre)
python scripts/ops.py st --suite ST-06   # una sola
python scripts/ops.py st --si         # re-siembra antes (DESTRUCTIVO)
```

**Restauración por dataset** (`tests/st/conftest.py`): antes de CADA test
la base vuelve al estado exacto del seed — `DROP/CREATE DATABASE …
TEMPLATE tpi115_seed` (copia física, ~1 s), `FLUSHDB` de Redis (sesiones,
revocaciones y contadores de rate-limit) y `stubs_map.json` restaurado.
La plantilla la crea `ops st` tras el seed (o con `--si`).

**Convenciones** (diseño §3.6.2.1): `auth(api, sub, modo)` implementa
`CRED(actor, modo)` — `VAL` = cookie de sesión real del login STUB,
`SIN`/`EXP`/`MAN` = sin credencial / JWT HS256 vencido / JWT con firma
incorrecta. Las credenciales de servicio son las `svc_*` del archivo
`database/secrets/service_credentials.local.txt` (gitignored).
Los escenarios de integraciones externas (INT-01/02/06/07) se fijan por
test editando `stubs_map.json`, que la app recarga por mtime; los fallos
del almacén de fotos se inyectan con la cabecera `X-ST-Fallo: fotos`
(solo STUB/PRUEBAS). Las preparaciones que el guion marca como "migrador"
(ajustar cupos, estados, CUM) se hacen por SQL directo a Postgres.

| Suite | Archivo | Cobertura DS |
|---|---|---|
| ST-01 | `test_st01_sesion.py` | DS-01.1–01.15: login por rol, 401 ×3, 403, rate-limit 429 |
| ST-02 | `test_st02_titulares.py` | DS-02.1–02.32: altas, rangos RN, catálogos/IdP timeout, auth |
| ST-03 | `test_st03_expediente.py` | DS-03.1–03.17: expediente propio, RN-19, campos bloqueados |
| ST-04 | `test_st04_fotos.py` | DS-04.1–04.22: formatos, tamaño 5 MB exacto, RN-09/10, EF-10 |
| ST-05 | `test_st05_citas.py` | DS-05.1–05.11: cupos RN-15, duplicada, 401/403 |
| ST-06 | `test_st06_carnes.py` | DS-06.1–06.26: emisión/renovación, aranceles, solvencias, idempotencia |
| ST-07 | `test_st07_cartas.py` | DS-07.1–07.20: carta de egresado, CUM, EF-13, INT-01/02 |
| ST-08 | `test_st08_ofrecidas.py` | DS-08.1–08.19: INT-03/INT-05, credenciales de servicio RN-21 |
| ST-09 | `test_st09_verificacion.py` | DS-09.1–09.20: vigencia carné, fronteras D-1/D/D+1, RBAC |
| ST-10 | `test_st10_entorno.py` | DS-10.1–10.10: /entorno admin, integraciones, 405 |

Desviaciones documentadas (el DDL impide el caso → `pytest.skip`):
DS-03.9 (no existe cancelación de campos), DS-07.9 y DS-08.9
(`carrera_finalizada` es `NOT NULL`; el "adaptador de lectura" del diseño
no puede producir ausencia — el límite real es `cum NULL`, cubierto).

## 9. Protocolos PNF (`tests/pnf/`)

Scripts bash + curl + docker, ejecutables desde la raíz del repo. Cada uno
imprime un transcript con timestamps; guárdalo como evidencia:

```sh
PNF02_LOG=docs/evidencias/pnf02.log bash tests/pnf/pnf02_tolerancia_fallos.sh
PNF06_LOG=docs/evidencias/pnf06.log bash tests/pnf/pnf06_revocacion.sh
```

### `pnf02_tolerancia_fallos.sh` — PNF-02 opción (b) (EF-03/EF-11, RNF-05)

Login → `docker compose stop postgres` (caída forzada) → verifica que las
operaciones que requieren BD responden `503 ERR_BD_NO_DISPONIBLE` en
formato único y que una escritura no queda confirmada a medias →
`docker start postgres` → la **misma sesión** (viva en Redis) vuelve a
responder 200 y la API se recupera sola (`pool_pre_ping`).

### `pnf06_revocacion.sh` — PNF-06 (EF-06, RNF-04/05/11, RESTR-05)

Verifica: rotación de nodos en `/info`; `POST /sesion/cierre` → la cookie
revocada recibe `401 ERR_TOKEN_REVOCADO` en 6 peticiones repartidas por el
balanceador entre app1/app2/app3 (la revocación `revocado:{jti}` es del
Redis compartido); 403 de rol sin permiso; 401 de credencial de servicio
ausente/alterada; redirect HTTP→HTTPS y cabeceras de seguridad; 429 al 6.º
login fallido por IP; y ausencia de secretos en las respuestas.

> Nota: el rate-limit de login es por IP y ventana de 60 s — los dos
> protocolos consumen logins; dejar ≥60 s entre corridas consecutivas de
> PNF-02/PNF-06 (el assert de fuerza bruta es sobre el ÚLTIMO intento).

## 10. Resultados conocidos

| Prueba | Resultado | Evidencia |
|---|---|---|
| Suites ST-01..ST-10 | **188 passed, 3 skipped** (skips = desviaciones documentadas §8) en ~63 s | `python scripts/ops.py st` |
| PNF-02 (b) | **11/11 ok** — 503 `ERR_BD_NO_DISPONIBLE`, sesión viva en Redis, escritura no confirmada | `docs/evidencias/pnf02_20261207_0949.log` |
| PNF-06 | **25/25 ok** — revocación en los 3 nodos, 403/401 RBAC, HTTPS+cabeceras, 429 fuerza bruta | `docs/evidencias/pnf06_20261207_0946.log` |
| Suites ST-11..17 | Pasan (pytest verde sobre la BD sembrada) | `pytest tests/unit -v` |
| Smoke E2E | Flujo completo OK en dev | salida `smoke_e2e.sh` |
| Balanceo | `node_id` rota 4/4/4 en 12 requests | `/api/v1/info` |
| Sesión entre nodos | `carne_sesion` válida en app1/2/3 | Redis compartido |
| Stack VPN | `https://registro.campus.dpdns.org:8443` accesible con cert válido vía proxy (fallback `10.77.2.10:9443` autofirmado) | despliegue real |
| PWA | `manifest` + `sw.js` 200, instalable | build de nginx |

> Las pruebas de carga completas (30 VUs × 5 min) y la inter-grupos formal
> son actividades de la ventana de pruebas de la VPN — ver
> `curso/etapas/etapa4-pruebas.md` para el estado del informe.
