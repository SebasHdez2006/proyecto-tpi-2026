# Procedimiento 20 — Automatización operativa (`ops`, launcher, CI)

> Caso: quieres levantar, verificar, respaldar, probar o integrar el sistema
> **sin recordar comandos sueltos**. Todo pasa por un único núcleo
> (`scripts/opslib/`, solo stdlib de Python) que comparten tres caras:
>
> | Cara | Para quién | Cómo |
> |---|---|---|
> | **CLI** | terminal, tareas programadas, CI | `python scripts/ops.py <comando>` |
> | **GUI** | operación diaria en el PC servidor | `python launcher/app.py` (pestañas Arranque / Operación / Integración) |
> | **CI** | cada push y PR | `.github/workflows/ci.yml` |
>
> Los procedimientos 09 (respaldo) y 17 (arranque) siguen describiendo el
> detalle manual; este es el camino corto recomendado.

## 1. Requisitos

- Python 3.10+ (sin paquetes extra) y Docker Desktop / Docker Engine con Compose v2.
- Solo para las pruebas de frontend: Node 20+ (`cd frontend && npm ci`).
- Solo para el smoke: `bash`, `curl` (en Windows, Git Bash) y `pip install Pillow`.
- Solo para la regresión de UI: `cd frontend && npx playwright install chromium` (una vez).

## 2. Comandos

```sh
python scripts/ops.py --help            # lista completa
python scripts/ops.py <comando> --help  # opciones de cada uno
```

| Comando | Qué hace |
|---|---|
| `init [--plantilla intranet\|internet\|example]` | Crea `deploy/.env` y `deploy/env/.env` desde las plantillas y genera secretos locales. **No pisa** archivos existentes. |
| `up [--build] [--modo intranet\|internet] [--idp] [--dev] [--mock]` | Comprueba el readiness de integración, levanta el stack y espera a `/health`. Con la base recién creada no espera: avisa de que falta `migrate`. Recuerda los overrides en `deploy/.ops.json` (gitignored) para que los demás comandos usen los mismos. |
| `down` | Detiene el stack. Nunca borra volúmenes. |
| `restart [servicios]` · `ps` · `logs [servicio] [-n N] [-f]` | Operación diaria. |
| `health [--espera N]` | Contenedores + `/api/v1/health` + rotación de los 3 nodos. |
| `watchdog [--intervalo S] [--una-vez]` | Vigila `/health`; tras 2 fallos seguidos ejecuta `compose up -d` y, si no basta, reinicia las apps. |
| `migrate` | Crea el rol `app_user` si falta y aplica `alembic upgrade head`. |
| `seed --si` | Re-siembra los datos de prueba (**destructivo**, exige `--si`). Regenera las credenciales `svc_*`. |
| `backup [--conservar N] [--destino DIR] [--solo-bd]` | Ver §4. |
| `restore [dump\|carpeta\|ultimo] --si [--config]` | Ver §4. |
| `backups` | Lista los respaldos. |
| `monitor [--sin-navegador]` | Levanta el panel `monitor/` en un contenedor efímero dentro de la red `backend` (sin puertos publicados ni dependencias en el host) → `http://localhost:8090` y abre el navegador. Equivale al botón "Panel monitor" del launcher y a `scripts/windows/Monitor.bat`. Se detiene con `docker stop tpi115-monitor`. |
| `test [--ui] [--solo PASO…]` | Cadena completa: `build`, `vitest`, `contraste`, `api`, `unit`, `smoke`. No se detiene en el primer fallo y resume al final. |
| `build` · `vitest` · `contraste` · `api` · `unit` · `smoke` · `ui [suite…]` | Cada paso por separado. |
| `readiness [--real] [--red] [--env ARCHIVO]` | Ver §5. |
| `integracion [check\|ofrecidas\|consumidas\|ensayo] [--escrituras]` | Ver §5. |

Todos devuelven código de salida 0 si todo fue bien y 1 si algo falló, así
que sirven tal cual en scripts y tareas programadas.

### Instalación desde cero

```sh
python scripts/ops.py init --plantilla example   # .env STUB + secretos locales
python scripts/ops.py up --build --dev           # --dev publica app1 en :8001 (smoke)
python scripts/ops.py migrate
python scripts/ops.py seed --si
python scripts/ops.py test
```

En el PC servidor de intranet el arranque normal sigue siendo el launcher
(**INICIAR TODO**), porque además conecta la VPN y ajusta la IP; el launcher
deja guardado el modo y `ops` lo reutiliza.

### Resolución de la imagen del monitor

El monitor obtiene dinámicamente la referencia de imagen del contenedor
del servicio `app1` mediante Docker Compose y `docker inspect`.
Comprueba que dicha imagen existe localmente antes de iniciar el panel.

Si el arranque falla, se informa el error de Docker sin producir una
excepción secundaria por incompatibilidad entre `str` y `bytes`.

### Protección de credenciales en registros

Los comandos que utilizan `_sin_claves` enmascaran las credenciales
presentes en URLs y las asignaciones de variables sensibles identificadas
por `core.SECRET_KEYS`.

Los registros deben revisarse antes de compartirse o incorporarse al
repositorio. El enmascaramiento no sustituye esta revisión.

## 3. Pruebas

| Paso | Dónde corre | Necesita |
|---|---|---|
| `build`, `vitest`, `contraste` | host (Node) | `frontend/node_modules` |
| `api` (`tests/api`) | contenedor efímero de la imagen del backend | stack levantado (o `--local` con `pip install -r tests/requirements-test.txt`) |
| `unit` (`tests/unit`) | ídem, contra el PostgreSQL del stack | migraciones + **seed recién aplicado** |
| `smoke` (`tests/e2e/smoke_e2e.sh`) | host, contra app1 `:8001` | `up --dev`, seed, login STUB (`IDENTIDAD_API_URL` vacío) |
| `ui` (`tests/ui/run.mjs`) | host, Chromium headless | Playwright instalado |

Notas aprendidas al automatizarlo:

- `tests/unit` verifica la volumetría del seed. El smoke crea datos, así que el
  orden es **seed → unit → smoke**; si `unit` falla por conteos, `seed --si` y repetir.
- Dos smokes en el mismo minuto chocan con `RATE_LOGIN_POR_MIN`. Esperar 60 s.
- `ui` ejecuta los mismos `tests/ui/*.func.js` que antes solo corrían por
  Playwright MCP (siguen siendo válidos allí). Falla si hay errores de página
  o violaciones axe `critical`/`serious`; deja el detalle en
  `tests/ui/.salida/resumen.json`. `capturas-manual` solo corre con `--todas`
  porque reescribe las imágenes del manual.

## 4. Respaldo y restauración

```sh
python scripts/ops.py backup                  # backups/AAAA-MM-DD_HHMMSS/
python scripts/ops.py backups
python scripts/ops.py restore ultimo --si     # o una carpeta / archivo .dump
```

Cada respaldo contiene `tpi115.dump` (`pg_dump -F c`, verificado por firma y
SHA-256), `config/` (`deploy/.env`, `deploy/env/.env`, `database/secrets/`,
`deploy/certs/`) y `MANIFIESTO.json`. Se conservan los últimos 14
(`--conservar N`; 0 = no rotar). El destino por defecto es `backups/`
(gitignored) y se cambia con `--destino` o la variable `TPI_BACKUP_DIR`.

> ⚠ El respaldo **contiene secretos**. Apunta `TPI_BACKUP_DIR` a otro disco o
> a una carpeta sincronizada cifrada: un respaldo en el mismo disco no protege
> de la pérdida del PC.

`restore` exige `--si`, guarda antes un respaldo de seguridad de la BD actual,
detiene las apps, restaura y espera a `/health`. Con `--config` restaura
también `.env`, secretos y certificados.

## 5. Integración con los otros grupos

```sh
python scripts/ops.py readiness            # ¿el .env actual está completo?
python scripts/ops.py readiness --real     # ¿qué faltaría para pasar a REAL?
python scripts/ops.py integracion ofrecidas   # INT-03/05/08 con cada svc_*
python scripts/ops.py integracion consumidas --activas  # solo INT-01/07 activos en el .env
python scripts/ops.py integracion ensayo      # todo, contra un mock interno
```

- **Readiness**: con `INTEGRACION_MODO=REAL`, cada URL o token vacío es un
  `503` en su endpoint. `readiness` lo dice antes, variable por variable y con
  el grupo que debe la entrega. `up` y el launcher **se niegan a arrancar** en
  REAL incompleto (`up --sin-readiness` para forzarlo). Cada nodo lo deja
  además como advertencia en su log de arranque.
- **Conformidad**: `integracion` ejecuta el checklist del manual de integración
  (§6) y escribe un informe en `reportes/` (gitignored) que se puede enviar al
  grupo correspondiente. Las «consumidas» se prueban con nuestro cliente real
  desde dentro de `app1`, incluyendo el caso de token inválido. `--escrituras`
  añade INT-06 (crea e inactiva la cuenta de prueba `TPI115CHK01` en Identidad).
- **Ensayo**: `deploy/docker-compose.mock.yml` levanta un simulador de los
  sistemas externos (`scripts/mock/externos_mock.py`, solo red interna) con los
  contratos del manual. Permite validar el modo REAL de punta a punta **antes**
  de que los otros grupos entreguen. No toca el `.env`.
- **Códigos de catálogo**: el chequeo compara `facultad_codigo` /
  `carrera_codigo` de la BD con el catálogo y reporta las diferencias. No las
  corrige: la migración de códigos es una decisión pendiente con el grupo de
  catálogos (manual de integración §3.3.1) y es requisito del corte a REAL.

## 6. Arranque desatendido (Windows)

```bat
scripts\windows\Instalar-Tareas.bat          & rem instala
scripts\windows\Instalar-Tareas.bat /quitar  & rem elimina
```

Registra dos tareas en el Programador de tareas:

| Tarea | Cuándo | Qué ejecuta |
|---|---|---|
| `TPI115-Arranque` | al iniciar sesión (+1 min) | `launcher/app.py --auto --watchdog`: espera a Docker, conecta la VPN, levanta el stack con la configuración guardada (3 intentos) y se queda vigilando `/health`. Registro en `launcher/auto.log`. |
| `TPI115-Respaldo` | diario 02:00 | `ops.py backup --conservar 14` |

Requisitos: haber pulsado **INICIAR TODO** una vez en la GUI (crea
`launcher/config.json`) y activar en Docker Desktop *Start Docker Desktop when
you sign in*. Todos los servicios tienen `restart: unless-stopped`, así que
tras un reinicio de Docker el stack vuelve solo.

## 7. CI

`.github/workflows/ci.yml` corre en cada push a `main` y en cada PR:

| Job | Pasos |
|---|---|
| `frontend` | `build`, `vitest`, `contraste`, `ui` |
| `api` | `pytest tests/api` |
| `stack` | `init` → `up --build --dev` → `migrate` → `seed` → `health` → `unit` → `integracion ofrecidas` → `smoke` → `backup` |

El job `stack` usa los mismos comandos que un integrante en su PC: si el CI
pasa, la instalación desde cero del §2 funciona.
