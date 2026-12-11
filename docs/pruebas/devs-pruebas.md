# Manual de pruebas para DEVs

> Cómo ejecutar y **escribir** pruebas en el proyecto: suites unitarias de
> datos, smoke E2E, tests de UI (contraste/E2E/axe), carga k6 y el
> checklist que debe pasar antes de commitear.

## 1. Entorno de pruebas

| Entorno | Cómo levantarlo | Para qué |
|---|---|---|
| **Stack dev** (recomendado) | `cd deploy && docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d --build` | Expone app1 en `:8001`, Postgres `:55432`, Redis `:57379` — todo lo que las suites necesitan |
| **Stack normal** | `docker compose up -d --build` | Simula producción local (`:8080`/`:9443`) |
| **BD migrada+sembrada** | `python database/seed/seed_data_v2.py` con `APP_ENTORNO=PRUEBAS` | Requisito de `tests/unit` y del smoke |

> Las unitarias **no** tocan la API — ejercitan el DDL directo sobre
> Postgres. Cada test corre en su transacción con ROLLBACK: el seed nunca
> se contamina.

## 2. Correr las suites

### Unitarias (`tests/unit/` — pytest)

```sh
TEST_DATABASE_URL=postgresql://app_user:***@localhost:55432/tpi115 \
TEST_MIGRADOR_DATABASE_URL=postgresql://tpi115:***@localhost:55432/tpi115 \
python -m pytest tests/unit -v
```

- Un solo test: `pytest tests/unit/test_st13_franjas_citas.py -v`
- Por nombre: `pytest tests/unit -k "cupo" -v`
- Fallos guardados: `pytest --lf` (últimos que fallaron)

### Smoke E2E (`tests/e2e/smoke_e2e.sh`)

```sh
bash tests/e2e/smoke_e2e.sh    # BASE=http://localhost:8001/api/v1 por defecto
```

Recorre el flujo API completo: salud → sesión STUB → RBAC → titulares →
citas → fotos → carné → carta → bitácora. Imprime `ok`/`XX` por chequeo.

### Contraste WCAG (`tests/ui/contraste.mjs`)

```sh
node tests/ui/contraste.mjs    # desde la RAÍZ del repo
```

Verifica los 44 casos de contraste (texto/fondo, botón/estado) contra WCAG
2.x en ambos temas. **Si añades un color a `tokens.css`, este test es
obligatorio** — un par por debajo de 4.5:1 rompe el build de calidad.

### Tests de UI E2E/axe (`tests/ui/*.func.js`)

Se ejecutan con el runner local `node tests/ui/run.mjs` (o
`python scripts/ops.py ui`) y también con la herramienta MCP
`browser_run_code_unsafe` de Playwright — ver §4:

| Archivo | Qué hace |
|---|---|
| `e2e-vistas.func.js` | Recorre las 13 vistas en los 3 roles con API mockeada; reserva cita, revisión de fotos, previews, filtro bitácora |
| `axe-vistas.func.js` | axe-core sobre login + vistas de estudiante (desktop) |
| `nav-movil.func.js` | Barra inferior móvil + panel "Más" + `/ui` en 390px |
| `axe-movil.func.js` | axe en móvil: inicio, sheet "Más", catálogo `/ui` |
| `capturas-manual.func.js` | Regenera las capturas de `docs/img/`. `01-login.png` requiere build con las vars `VITE_IDP_*` de `deploy/.env` (botón OIDC); con build STUB esa captura se conserva |

Requisito: `cd frontend && npm run build && npm run preview`
(el preview sirve `dist/` en `http://localhost:4173`).

### Carga (`tests/load/` — k6)

```sh
k6 run -e BASE_URL=https://localhost:9443 tests/load/nodes.js
k6 run -e BASE_URL=https://localhost:9443 -e FRANJA_LLENA_ID=67 \
       -e FRANJA_CON_CUPO_ID=68 tests/load/pnf01_concurrencia.js
```
### Protocolos no funcionales (PNF)

Ejecutar exclusivamente sobre un entorno local de pruebas con
integraciones STUB, datos preparados y respaldo disponible.

#### PNF-01 — Concurrencia

1. Verificar que la franja 67 esté llena.
2. Verificar que la franja 68 tenga capacidad para cinco citas,
   dos ocupadas y tres disponibles.
3. Generar sesiones vigentes desde el monitor
   (Sesiones de carga — PNF-01).
4. Ejecutar:

```sh
k6 run --insecure-skip-tls-verify \
  -e BASE_URL=https://localhost:9443 \
  tests/load/pnf01_concurrencia.js
```

La carrera por los tres cupos disponibles utiliza 30 solicitudes concurrentes.
Se esperan tres respuestas HTTP 201, 27 respuestas HTTP 409 con
ERR_SIN_CUPO y ninguna respuesta inesperada.

El escenario mixto exige un p95 de lecturas menor o igual a 2000 ms.
Complementar el resultado con consultas a PostgreSQL que comprueben
la persistencia de las citas y la ausencia de sobreasignación.

#### PNF-02 — Tolerancia a fallos

Además del script original de parada controlada, se dispone de una
prueba de caída abrupta de PostgreSQL mediante SIGKILL.

```sh
mkdir -p docs/evidencias
PNF02_LOG=docs/evidencias/pnf02-caida-abrupta.log \
BASE=https://localhost:9443 \
bash tests/pnf/pnf02_caida_abrupta.sh
```

La prueba verifica respuestas HTTP 503 controladas, ausencia de
patrones de trazas internas en las respuestas, recuperación en un
máximo de 300 segundos, conservación de la sesión y ausencia de
modificaciones en el contacto cuya actualización fue rechazada.

No ejecutar sobre producción ni sobre servidores compartidos en uso.

#### PNF-06 — Revocación distribuida

```sh
PNF06_LOG=docs/evidencias/pnf06-revocacion.log \
BASE=https://localhost:9443 \
bash tests/pnf/pnf06_revocacion.sh
```

Comprueba la revocación de sesiones, permisos, credenciales de
servicio, cabeceras de seguridad y limitación de solicitudes.
Complementar con los registros de los tres nodos para acreditar
la revocación distribuida.

## 3. Escribir tests nuevos — patrones

### Backend / datos → `tests/unit/test_stNN_*.py`

```python
from conftest import mk_titular, mk_cuenta, expect_pg_error

def test_algo(cur, conn):
    tid = mk_titular(cur)                      # crea titular en la transacción
    # ... SQL bajo prueba ...
    expect_pg_error(cur, conn, "23514", "INSERT INTO ...")  # exige SQLSTATE
```

Reglas: fixtures `cur`/`conn` (app_user) y `cur_admin`/`conn_admin`
(migrador); asserts sobre SQLSTATE, no sobre mensajes; nunca commit — el
fixture hace ROLLBACK solo.

### Endpoint nuevo → smoke + (ideal) unit del DDL afectado

Agregar el chequeo al final de `tests/e2e/smoke_e2e.sh` siguiendo el
patrón `check "nombre" <cmd>` existente.

### Vista nueva → `tests/ui/e2e-vistas.func.js`

1. Agregar la respuesta mock del endpoint en `p.route('**/api/v1/**')`.
2. Llamar `visitar('clave', 'Label del nav')` en el rol correspondiente.
3. Si tiene interacción, añadir aserciones como las de `cita_reserva`.

### Color/estilo nuevo → `contraste.mjs` + `tokens.css`

Todo color nuevo se define en **ambos** temas (`:root` y
`[data-theme="dark"]`) y se registra el par en `contraste.mjs`.

Mapa de suites: qué cubre cada una y cuándo correrla:

```mermaid
flowchart LR
    subgraph suites["tests/"]
        U["unit/ — pytest + psycopg<br/>DDL y reglas de negocio"]
        SM["e2e/smoke_e2e.sh<br/>humo API + flujos"]
        UI["ui/*.func.js — runner local / Playwright MCP<br/>vistas × roles + axe"]
        CC["ui/contraste.mjs<br/>44 casos WCAG"]
        LD["load/nodes.js — k6<br/>balanceo y resiliencia"]
    end
    U --> SM --> UI --> LD
    UI -.-> CC
    CC -.->|"al tocar tokens.css"| UI
```

## 4. Workflow de los tests de UI (importante)

Los `*.func.js` son funciones `(page) => {...}`. **Runner local** (un comando,
el mismo que usa el CI):

```sh
cd frontend && npm ci && npx playwright install chromium   # una vez
python scripts/ops.py ui                 # build si falta + las 4 suites
node tests/ui/run.mjs e2e-vistas         # una sola; --headed para verla
```

Levanta `vite preview`, sirve axe-core desde `node_modules` (sin CDN), falla
si hay errores de página o violaciones axe `critical`/`serious`, y deja el
JSON de cada suite en `tests/ui/.salida/resumen.json`. Las capturas van a
`tests/ui/.salida/` salvo con `--todas` (que además corre `capturas-manual`).

Siguen funcionando igual vía MCP:

```
1. cd frontend && npm run build && npm run preview   # sirve dist en :4173
2. Ejecutar el .func.js con browser_run_code_unsafe(filename="tests/ui/x.func.js")
3. Revisar el JSON que devuelve (resumen.vistas, errores, etc.)
```

**Gotchas aprendidos:**

- **`serviceWorkers: 'block'`** en el contexto — si no, el SW de la PWA
  intercepta `/api/*` y los mocks de `page.route` nunca ven las peticiones.
- Errores de página se capturan con `p.on('pageerror')` y `console` —
  un 404 "Mock sin ruta" suele ser un endpoint nuevo sin mock (agregarlo).
- Para screenshots: `p.screenshot({ path: 'tests/ui/screenshots/x.png' })` — las rutas
  relativas resuelven desde la raíz del repo.
- `page.setViewportSize` cambia el breakpoint responsive en caliente —
  así `nav-movil.func.js` prueba móvil y luego desktop en la misma sesión.

## 5. Checklist pre-commit / pre-push

Todo de una vez (proc. 20 §3): `python scripts/ops.py test` (añade `--ui`
para la regresión de UI). El CI corre lo mismo en cada push. Por partes:

```sh
cd frontend && npm run build        # compila limpio, JS < ~90 KB gz
node tests/ui/contraste.mjs         # 44 casos WCAG
# (opcional pero recomendado si tocaste vistas)
#   tests/ui/e2e-vistas.func.js + axe-vistas.func.js vía MCP
```

Si tocaste `backend/` o `database/`:

```sh
python -m pytest tests/unit -v      # verde
bash tests/e2e/smoke_e2e.sh      # PASS
```

## 6. Debugging de tests

| Problema | Diagnóstico |
|---|---|
| pytest "connection refused" | Postgres no está o puerto distinto — con `.dev.yml` es `:55432`, no `:5432` |
| Smoke da XX en sesión | `APP_ENTORNO` del seed debe ser `PRUEBAS`; verificar `stubs_map.json` |
| `*.func.js` timeout en `#login-code` | El mock devolvió sesión sin login — agregar flag `logueado` como en `e2e-vistas.func.js` |
| Mock no intercepta | Falta `serviceWorkers: 'block'` en el contexto |
| axe reporta color-contrast | El `code` inline tiene fondo tintado — usar `text-secondary`, no `text-muted`, sobre `surface-2` |
| k6 no encuentra tokens | `tests/load/tokens.json` se genera con las cuentas de carga (ver etapa4) |
