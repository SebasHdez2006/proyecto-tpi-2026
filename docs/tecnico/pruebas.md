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
    subgraph UI["tests/ui — frontend (node + Playwright MCP)"]
        CONTR[contraste.mjs<br/>42 pares WCAG]
        E2E[e2e-vistas.func.js<br/>13 vistas × 3 roles]
        AXE[axe-vistas / axe-movil<br/>0 violaciones]
        NAV[nav-movil.func.js<br/>barra inferior + Más]
    end
    subgraph VPN["Prueba entre grupos (VPN)"]
        G2[G2 despliega en 10.77.2.100]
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
| Contraste UI | node (`contraste.mjs`) | Pares de color WCAG 2.x en ambos temas | `frontend/dist` no hace falta |
| E2E/axe UI | Playwright MCP (`*.func.js`) | Vistas, navegación móvil, accesibilidad axe | `npm run preview` en :4173 |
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

### Pruebas OIDC contra el Keycloak local (`scripts/`)

Contra el stack intranet (`--profile idp`, Keycloak en `:8081`, app en `:9443`).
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

Las claves están en `secrets/credenciales.md` §4 (gitignored — nunca en el repo).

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
node tests/ui/contraste.mjs     # 42 pares WCAG — debe pasar siempre
cd frontend && npm run build && npm run preview   # dist en :4173
```

Los `*.func.js` son funciones `(page) => {...}` ejecutadas con
`browser_run_code_unsafe` (MCP Playwright) — **requieren contexto con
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
   (`https://10.77.2.100:9443`).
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

## 8. Resultados conocidos

| Prueba | Resultado | Evidencia |
|---|---|---|
| Suites ST-11..17 | Pasan (pytest verde sobre la BD sembrada) | `pytest tests/unit -v` |
| Smoke E2E | Flujo completo OK en dev | salida `smoke_e2e.sh` |
| Balanceo | `node_id` rota 4/4/4 en 12 requests | `/api/v1/info` |
| Sesión entre nodos | `carne_sesion` válida en app1/2/3 | Redis compartido |
| Stack VPN | `https://10.77.2.100:9443` accesible con cert autofirmado | despliegue real |
| PWA | `manifest` + `sw.js` 200, instalable | build de nginx |

> Las pruebas de carga completas (30 VUs × 5 min) y la inter-grupos formal
> son actividades de la ventana de pruebas de la VPN — ver
> `curso/etapas/etapa4-pruebas.md` para el estado del informe.
