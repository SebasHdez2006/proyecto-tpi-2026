# Procedimiento 03 — Cómo modificar la app

> Caso: quieres cambiar algo de la aplicación — un texto, una pantalla, un
> endpoint, una regla de negocio, el seed. Este manual cubre los 3 niveles:
> **frontend**, **backend** y **base de datos**.
>
> Regla de oro: **un solo código para todos los entornos** — los cambios van
> en el código fuente y se despliegan con rebuild; las diferencias de entorno
> van en `.env`, nunca en `if` por entorno.

## 0. Antes de tocar nada

```sh
cd "D:\Backup_Sebas\UES\Ciclo 6\TPI115\Proyecto_TPI115_2026"
git status                 # árbol limpio?
git pull origin main       # traer lo último
```

> Trabaja siempre sobre `main` actualizado y commitea seguido — el servidor
> corre la imagen construida desde git.

## 1. Mapa rápido — "quiero cambiar X, toco Y"

| Quiero cambiar… | Archivo(s) |
|---|---|
| Texto/etiqueta/color de una pantalla | `frontend/src/App.jsx` o `frontend/src/styles.css` |
| Una vista completa nueva | `frontend/src/App.jsx` (componente + entrada en `VISTAS_*`) |
| Llamada a la API / endpoint nuevo | `backend/app/api/v1/routers/<router>.py` + registrarlo en `router.py` |
| Regla de autorización (qué rol ve qué) | `backend/app/core/deps.py` (`exigir_*`) |
| Lógica de sesión/login | `backend/app/api/v1/routers/sesion.py` |
| Validación de payloads | modelos Pydantic en el router (`class XIn(BaseModel)`) |
| Mensaje/código de error | `backend/app/core/errors.py` (`CATALOGO`) |
| Variable de configuración | `backend/app/core/config.py` + `deploy/env/.env` |
| Esquema de BD (tabla, columna, CHECK) | `database/schema/schema_v2.sql` (idempotente) |
| Datos de prueba | `database/seed/seed_data_v2.py` |
| Escenario STUB (solvencia/multa) | `database/stubs/stubs_map.json` (vía seed) |
| Balanceo/TLS/puertos | `deploy/nginx/nginx.conf`, `deploy/.env` |
| Timeout/reintentos de APIs externas | `deploy/env/.env` (`INTEGRACION_*`) |
| Aranceles/vigencia de carné | `deploy/env/.env` (`ARANCEL_*`, `CARNE_VIGENCIA_DIAS`) |

Capas del código y flujo de una petición típica:

```mermaid
flowchart LR
    subgraph front["frontend/src/"]
        V["views/ por rol<br/>(VISTAS_BASE/STAFF/ADMIN)"] --> AJ["api.js"]
    end
    subgraph back["backend/app/"]
        RT["api/v1/routers/*<br/>+ deps.py (roles)"] --> SV["services/<br/>sesión · carné · carta"]
        SV --> MD["models/ SQLAlchemy"]
    end
    AJ -->|"HTTPS /api/v1"| RT
    MD --> PG[("PostgreSQL")]
    SV -.->|"sesiones, rate-limit"| RD[("Redis")]
    subgraph datos["database/"]
        SCH["schema_v2.sql"]
        SEED["seed_data_v2.py"]
    end
    SCH --> PG
    SEED --> PG
```

## 2. Modificar el FRONTEND (React)

Todo el frontend está en `frontend/src/`:

- **`App.jsx`** — componentes y vistas (login, expediente, foto, citas,
  carné, carta, gestión staff, admin). Las vistas se registran en
  `VISTAS_BASE` / `VISTAS_STAFF` / `VISTAS_ADMIN` (~línea 1523).
- **`api.js`** — **único** punto de contacto con el backend. Para un
  endpoint nuevo, agregar el método aquí (ver §2.1).
- **`styles.css`** — estilos con variables CSS (tema claro/oscuro).

### 2.1 Agregar un endpoint nuevo (ejemplo)

**Backend** (`backend/app/api/v1/routers/titulares.py`):
```python
@router.get("/titulares/{tid}/algo-nuevo")
async def algo_nuevo(tid: int, actor: Actor = Depends(usuario_actual),
                     db: Session = Depends(get_db)):
    # ... lógica ...
    return {...}
```

**Frontend** (`frontend/src/api.js`):
```js
algoNuevo: (tid) => request(`/titulares/${tid}/algo-nuevo`),
```

y usar `api.algoNuevo(tid)` en el componente.

### 2.2 Probar el frontend en local (sin Docker)

```sh
cd frontend
npm install        # solo la primera vez
npm run dev        # http://localhost:5173 con hot-reload
```

> El dev server de Vite hace proxy de `/api` al backend — para probar
> contra el stack Docker usa el override `docker-compose.dev.yml`
> (app1 en `:8001`) o apunta `VITE_API_BASE` al backend real.

### 2.3 Build de producción

```sh
cd frontend && npm run build    # genera dist/ — lo que sirve nginx
```

## 3. Modificar el BACKEND (FastAPI)

Estructura en `backend/app/`:

```
api/v1/router.py      ← registra los routers (prefijo /api/v1)
api/v1/routers/       ← endpoints (sesion, titulares, documentos, admin, ofrecidas, health, info)
core/config.py        ← Settings (pydantic-settings, lee env vars)
core/deps.py          ← autenticación/autorización (Actor, exigir_*)
core/errors.py        ← ApiError + CATALOGO de error_code
models/domain.py      ← modelos SQLAlchemy (11 tablas)
services/             ← session_store (Redis), externals (STUB/REAL), redis_client, util
db/session.py         ← engine + get_db (Depends)
```

### 3.1 Reglas al tocar el backend

- **Auth**: los endpoints de usuario usan `Depends(usuario_actual)`;
  staff `Depends(exigir_staff)`; admin `Depends(exigir_admin)`; servicios
  `Depends(servicio_actual)`. Nunca confíes en datos del body para
  `titular_id` — usa `titular_del_actor(actor, db)` (RN-25).
- **Errores**: lanza con `raise_err("ERR_...", "mensaje", http)` — nunca
  devuelvas `{"error": ...}` a mano. Agrega el código al `CATALOGO` si es nuevo.
- **Bitácora**: acciones sensibles → `util.bitacora(db, actor, "ACCION", ...)`
  antes del `db.commit()`.
- **Idempotencia**: POSTs de trámites aceptan `idempotency_key` (UUID).

### 3.2 Validar sintaxis sin levantar todo

```sh
cd backend
python -c "import app.main"    # importa sin error = sintaxis OK
# o con el contenedor:
docker compose exec app1 python -c "import app.main"
```

## 4. Modificar la BASE DE DATOS

### 4.1 Cambio de esquema (tabla/columna/CHECK/índice)

Editar `database/schema/schema_v2.sql` — es **idempotente** (`IF NOT EXISTS`,
`CREATE OR REPLACE`), así que se puede re-ejecutar:

```sh
# Aplicar como usuario MIGRADOR (tpi115), no app_user
psql "postgresql://tpi115:***@localhost:55432/tpi115" -f database/schema/schema_v2.sql
# (55432 es el puerto dev del override; en el stack VPN es interno :5432)
```

> **No hay migraciones Alembic versionadas** para v2 — el esquema ES el
> SQL. Para cambios destructivos (renombrar/ borrar columna con datos),
> hay que escribir el ALTER manual y luego actualizar `schema_v2.sql` para
> que una instalación nueva quede igual.

### 4.2 Cambiar datos de prueba

Editar `database/seed/seed_data_v2.py` y re-ejecutar:

```sh
APP_ENTORNO=PRUEBAS python database/seed/seed_data_v2.py
```

> ⚠️ **Destructivo**: el seed hace TRUNCATE de las tablas de datos — borra
> todo lo creado en la sesión. Usar solo en PRUEBAS/DESARROLLO, nunca con
> datos reales que quieras conservar. Para agregar datos sin borrar,
> insertar a mano con SQL o extender el seed.

### 4.3 Escenarios STUB (solvencias/multas)

`database/stubs/stubs_map.json` lo genera el seed. Para cambiar escenarios:
editar el seed y re-ejecutar, **o** editar el JSON a mano (se recarga por
mtime sin restart). Escenarios válidos: `solvente`, `deuda_matricula`,
`deuda_mensualidad`, `multa_pendiente`, `timeout`.

## 5. Desplegar el cambio al servidor VPN

Una vez commiteado:

```sh
cd "D:\Backup_Sebas\UES\Ciclo 6\TPI115\Proyecto_TPI115_2026"
git add -A && git commit -m "descripcion del cambio" && git push origin main

cd deploy
git pull origin main               # en el equipo servidor (si es otro)
docker compose up -d --build       # reconstruye lo que cambió
docker compose ps                  # verificar healthy
```

> Si el cambio es **solo frontend**, el rebuild es de la imagen nginx
> (~1-2 min). Si es **solo backend**, rebuild de app1/2/3. Si es **solo
> `.env` o `stubs_map.json`**, no hace falta rebuild — `docker compose
> restart <servicio>` o nada (stubs se recarga solo).

## 6. Verificar que el cambio funciona

```sh
# Balanceo intacto
curl -k https://10.77.2.100:9443/api/v1/info      # rota app1/2/3
# Salud
curl -k https://10.77.2.100:9443/api/v1/health    # ok
# El cambio específico (ej. nuevo endpoint)
curl -k https://10.77.2.100:9443/api/v1/<ruta>    # con cookie de sesión
# En el navegador: https://10.77.2.100:9443
```

## 7. Errores comunes al modificar

| Problema | Causa | Solución |
|---|---|---|
| `docker compose up` no reconstruye | caché de Docker | `docker compose build --no-cache <svc>` o `docker system prune` |
| Frontend no refleja el cambio | `dist/` viejo en la imagen | rebuild de nginx (incluye `npm run build`) |
| 502 tras rebuild | app no arrancó (error de import/sintaxis) | `docker compose logs app1` → corregir → rebuild |
| `ERR_CONFIGURACION_INVALIDA` | falta una env var nueva en `config.py` | agregarla a `deploy/env/.env` y restart |
| Sesión "no existe" tras rebuild | Redis se reinició o `REDIS_URL` cambió | `docker compose restart redis` + verificar volumen |
| Cambio de esquema no aplica | se corrió como `app_user` (sin DDL) | usar el usuario migrador `tpi115` |
| Seed borró mis datos de prueba | TRUNCATE del seed | era destructivo — re-sembrar o insertar a mano |

## 8. Flujo recomendado para un cambio no trivial

1. `git pull` → rama o directo en `main` (proyecto pequeño).
2. Hacer el cambio mínimo.
3. Probar en local (`npm run dev` / `uvicorn` / dev compose).
4. Commit con mensaje claro.
5. Push → en el servidor `git pull` + `docker compose up -d --build`.
6. Verificar con los curls del §6 + la vista en el navegador.
7. Si algo falla → `git revert` del commit + rebuild (rollback).
