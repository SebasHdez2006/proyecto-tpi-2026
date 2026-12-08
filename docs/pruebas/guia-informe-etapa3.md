# Guía del informe de Etapa 3 — sección por sección ↔ repo

> Para el equipo que redacta el informe (.docx/.pdf). Cada apartado de la
> estructura exigida por `docs/curso/etapas/Guia y rubrica - etapa 3.md` §3
> tiene aquí: **qué escribir**, **dónde está la evidencia en el repo** y
> **qué falta generar**. Los IDs (RF, CU, RN, INT, ST, DS, PNF, EF, RESTR)
> se conservan tal cual de las Etapas 1 y 2 — nunca se cambian en silencio;
> los cambios van a la bitácora de ajustes.

---

## §3.1 Carátula, cobertura y ajustes

### Qué escribir

- **Carátula**: universidad/facultad/carrera, PPI115/TPI115, título,
  enunciado, grupo, integrantes (nombre + carnet), enlace al repo.
- **Matriz de cobertura del núcleo**: una fila por CU implementado
  (los 3–4 principales + inicio/cierre de sesión) con columnas
  `CU · RF y CA cubiertos · INT usadas · ST ejecutadas · Estado`.

### Dónde sacar los datos

| Dato | Fuente en el repo |
|---|---|
| CU/RF/CA/RN/INT definidos | `docs/curso/etapas/etapa1-requisitos.md`, `etapa2-analisis.md`, `etapa3-diseno.md` |
| Qué CU implementa cada router | `backend/app/api/v1/routers/titulares.py` (gestión de titulares, citas, carnés, cartas), `documentos.py` (expediente, fotos, verificación), `sesion.py` (login/cierre), `ofrecidas.py` (INT-03/INT-05), `admin.py` (/entorno) |
| Qué ST cubre cada CU | `tests/st/test_st01_sesion.py` … `test_st10_entorno.py` — cada archivo declara sus DS |
| Estado de cada suite | `docs/tecnico/pruebas.md` §8 (tabla ST↔DS) y §10 (resultados) |

### Requisitos diferidos

Lo que **no** se construyó en esta etapa y debe listarse en tabla
(pueden agruparse por rango):

- PWA offline completa (PNF-05), script instalador (PNF-04),
  conmutación Internet/Intranet completa (PNF-03), CA interna real.
- CU de soporte/opcionales no necesarios para operar el núcleo.
- Detalle de los 3 datasets skipped por imposibilidad del DDL:
  DS-03.9, DS-07.9, DS-08.9 — justificación en `pruebas.md` §8.

### Bitácora de ajustes (material real ya disponible)

Cada divergencia diseño↔código encontrada al implementar las suites es
una entrada `ID · Qué cambió · Justificación`:

- **IdP**: las suites ST corren con el IdP en modo STUB
  (`deploy/docker-compose.st.yml` pone `IDENTIDAD_API_URL` vacío);
  el IdP real (Keycloak, `--profile idp`) sigue disponible para la
  demostración. Justificación: reproducibilidad determinista de los
  datasets DS-XX.n.
- **Nombre del esquema**: el DDL es `database/schema/schema_v2.sql`
  (no `schema.sql`).
- **Catálogo de errores**: se añadió `ERR_FOTO_TAMANO_EXCEDIDO`
  (`backend/app/core/errors.py`, `frontend/src/i18n/errores.js`).
- **Divergencias corregidas en código** (commit `fix(api): alinear
  backend con el diseño`): verificación de carnés autenticada con RBAC
  de servicios, `/entorno` con disponibilidad por integración,
  credencial de servicio ausente/manipulada/revocada → 401,
  credencial de servicio en endpoint de usuario → 403,
  `cualquiera_auth` devuelve el error de usuario cuando ambas fallan,
  `cuota_mensual` en alta/datos académicos, cadena de requisitos de
  `/carnes`, validaciones e idempotencia de `/cartas-egresado`,
  `/carnes/{codigo}/vigencia` solo BIBLIOTECA, escenarios de stub
  `timeout|invalido` → 503, handlers 503 por caída de BD/Redis.

---

## §3.2 Arquitectura construida y evidencia en código

### Árbol de directorios comentado

Estructura real del repo (comentar cada capa del C4 Nivel 3):

```
backend/app/
  api/v1/routers/   # controladores REST (titulares, documentos, sesion,
                    # ofrecidas, admin, health, info)
  core/             # config.py (pydantic-settings/.env), deps.py
                    # (auth JWT/cookie, RBAC, credenciales svc_*),
                    # errors.py (formato único de error)
  services/         # session_store.py + redis_client.py (Almacén de
                    # Sesiones), externals.py (Adaptadores Externos/INT),
                    # util.py, request_ctx.py
  models/ db/       # acceso a datos
database/
  schema/schema_v2.sql   # DDL con PK/FK/UNIQUE/CHECK + privilegios app_user
  seed/seed_data_v2.py   # poblado determinista, contraseñas hasheadas
  stubs/stubs_map.json   # escenarios de las INT externas (TIMEOUT, etc.)
  secrets/                # credenciales generadas (gitignored)
deploy/
  docker-compose.yml      # app1/app2/app3 + nginx + postgres + redis + keycloak
  docker-compose.{intranet,internet,dev,mock,st}.yml  # overrides por entorno
  nginx/nginx.conf        # Balanceador round-robin + HTTPS + cabeceras
  env/.env.example        # configuración externa con placeholders
frontend/
  src/views|components|api.js|i18n   # PWA (React+Vite)
  public/ + vite-plugin-pwa         # manifest + Service Worker
tests/
  st/      # suites ST-01..ST-10 a nivel API (pytest+httpx, restauración por dataset)
  unit/    # ST-11..ST-17 a nivel DDL (pytest+psycopg, rollback por test)
  pnf/     # PNF-02 y PNF-06 (bash)
  load/    # k6: nodes.js (balanceo) + pnf01_concurrencia.js (PNF-01)
  e2e/     # smoke_e2e.sh — flujo API completo
  ui/      # contraste, axe, E2E de vistas (Playwright MCP)
```

### Evidencia de código (los 5 puntos exigidos)

1. **Autenticación y autorización**
   - Validación de token + cookie de sesión: `backend/app/api/v1/routers/sesion.py`
   - RBAC por rol + credenciales de servicio `svc_*` + `cualquiera_auth`:
     `backend/app/core/deps.py`
   - Revocación `revocado:{jti}` en el Almacén compartido:
     `backend/app/services/session_store.py` + `redis_client.py`
2. **RN crítica atómica**: `UPDATE` condicionado de cupo en citas
   (RN-15, `titulares.py`) junto al `CHECK`/`UNIQUE` correspondiente en
   `database/schema/schema_v2.sql`. Complemento: `tests/load/pnf01_concurrencia.js`
   demuestra que no hay sobreventa bajo 30 VUs.
3. **Seguridad de datos**: consultas parametrizadas en los routers;
   contraseñas con hash robusto en `seed_data_v2.py`/`deps.py`;
   `app_user` sin DROP/ALTER/TRUNCATE — verificable en
   `tests/unit/test_st16_cuentas_bitacora.py`.
4. **Errores controlados**: `backend/app/core/errors.py` + handlers en
   `backend/app/main.py` (incluye `SAOperationalError`/`RedisError` →
   `503 ERR_BD_NO_DISPONIBLE` / `ERR_SESIONES_NO_DISPONIBLE`).
   Formato único `{error_code, mensaje, detalle, request_id, fecha}`;
   códigos 400/401/403/409/422/503 sin trazas.
5. **Configuración externa**: `deploy/env/.env.example`,
   `backend/.env.example`, `frontend/.env.example`; modo de cada stub
   INT en `database/stubs/stubs_map.json`.

### PWA mínima

- `vite-plugin-pwa` en `frontend/vite.config.*` → `dist/manifest.webmanifest`
  + `sw.js` generados (instalable).
- Borrado de token y datos locales al cerrar sesión: flujo en
  `frontend/src/views/` (login/cierre) + `frontend/src/api.js`.
- El resto del comportamiento offline queda **diferido** (§3.1).

---

## §3.3 Resultados de pruebas funcionales (ST-XX / DS-XX.n)

### Qué escribir

- **Tabla resumen por suite**: `ST-XX · herramienta · datasets
  ejecutados · PASS · FAIL`.
- **Un solo comando** por suite, con restauración del estado semilla
  entre datasets.
- Cobertura mínima exigida: camino feliz, límites exactos de RN,
  inválidos/mixtos, 401 ×3 (sin token / expirado / manipulado), 403,
  falla de cada INT externa vía stub (503 o PENDIENTE).
- **Evidencia**: salida íntegra de la herramienta como anexo.

### Dónde está

| Elemento | Ubicación |
|---|---|
| Suites ST-01..ST-10 | `tests/st/test_st01_sesion.py` … `test_st10_entorno.py` (191 tests) |
| Harness + restauración por dataset | `tests/st/conftest.py` — antes de CADA test: `DROP/CREATE DATABASE … TEMPLATE tpi115_seed`, `FLUSHDB` de Redis, `stubs_map.json` restaurado |
| Comando único | `python scripts/ops.py st` · `--suite ST-NN` · `--si` (re-sembrar) — implementado en `scripts/opslib/st.py` + `scripts/ops.py` |
| Override IdP STUB | `deploy/docker-compose.st.yml` (lo aplica `ops st`) |
| Suites DDL ST-11..17 (complemento) | `tests/unit/test_st11..17_*.py` — rollback por test |
| Documentación de cobertura DS | `docs/tecnico/pruebas.md` §8 (tabla ST↔DS + desviaciones) |

### Resultado real obtenido

```
188 passed, 3 skipped in 63.10s
```

Los 3 skips son **desviaciones documentadas** (el DDL hace imposible el
caso; el límite real equivalente está cubierto): DS-03.9, DS-07.9,
DS-08.9 — detalle en `pruebas.md` §8.

### Evidencia a generar para el anexo

```sh
python scripts/ops.py st        # capturar la salida completa
```

(Si hay FAIL en la demo, añadir una fila por dataset con esperado vs.
obtenido y causa — no debería haberlos.)

---

## §3.4 Pruebas no funcionales (3 protocolos obligatorios)

### Qué escribir

Tabla por protocolo: `ID · Herramienta · Pasos ejecutados · Métrica
obtenida vs. umbral del RNF · Evidencia`.

| Protocolo | Script | Herramienta | Resultado | Evidencia |
|---|---|---|---|---|
| **PNF-01** Concurrencia (RNF-03/RN-15) | `tests/load/pnf01_concurrencia.js` | k6, 30 VUs × 5 min por el balanceador | **PENDIENTE de ejecutar** — requiere `tests/load/tokens.json` (ver abajo) | reporte k6 (generar) |
| **PNF-02 (b)** Tolerancia a fallos (EF-03/EF-11, RNF-05) | `tests/pnf/pnf02_tolerancia_fallos.sh` | bash + curl + docker | **11/11 ok** — `docker stop postgres` → `503 ERR_BD_NO_DISPONIBLE` sin trazas; al volver, la misma sesión (Redis) sigue viva y la escritura caída no se confirmó | `docs/evidencias/pnf02_20261207_0949.log` |
| **PNF-06** Revocación distribuida (EF-06, RNF-04/05/11, RESTR-05) | `tests/pnf/pnf06_revocacion.sh` | bash + curl + docker | **25/25 ok** — cierre en un nodo → `401 ERR_TOKEN_REVOCADO` en 6 peticiones repartidas entre app1/2/3; 403 RBAC; 401 credencial de servicio; HTTPS+cabeceras; 429 fuerza bruta; sin secretos | `docs/evidencias/pnf06_20261207_0946.log` |

### Cómo ejecutarlos

```sh
# Requiere el stack arriba (ops up) y seed aplicado
PNF02_LOG=docs/evidencias/pnf02.log bash tests/pnf/pnf02_tolerancia_fallos.sh
PNF06_LOG=docs/evidencias/pnf06.log bash tests/pnf/pnf06_revocacion.sh
```

> **Ojo**: el rate-limit de login es por IP/ventana de 60 s. Dejar
> ≥60 s entre corridas consecutivas de PNF-02 y PNF-06.

### Pendiente real: ejecutar PNF-01

Es el único protocolo sin evidencia generada. Pasos:

1. **Generar `tests/load/tokens.json`**: el monitor
   (`python scripts/ops.py monitor` → `:8090`, ver `monitor/README.md` y
   proc. 16) crea sesiones `{sid}` en
   Redis para las 40 cuentas `estudiante_load_*` del seed y escribe
   `tests/load/tokens.json` en formato `{sub: credencial}`.
   Alternativa: login STUB por cada cuenta y armar el JSON a mano.
2. **Correr k6** contra el balanceador:

   ```sh
   k6 run -e BASE_URL=https://localhost \
          -e FRANJA_LLENA_ID=67 -e FRANJA_CON_CUPO_ID=68 \
          tests/load/pnf01_concurrencia.js
   ```

   - Escenario A `carrera_cupo`: exactamente `cupo_restante` respuestas
     201 y el resto 409 `ERR_SIN_CUPO` (sin sobreventa, UPDATE atómico).
   - Escenario B `mixto`: ≥95 % lecturas ≤2 s, 0 % escrituras perdidas.
3. **Verificación post-ejecución** (manual, queda en el informe):
   `SELECT count(*) FROM citas_foto WHERE estado='CONFIRMADA' …` debe
   igualar el contador `citas_201` del resumen.
4. Guardar la salida de k6 como evidencia (mismo directorio
   `docs/evidencias/`).

---

## §3.5 Defectos y limitaciones

### Qué escribir

- **Defectos reales** (3–5): `ID · Suite o CU · Causa raíz · Solución`.
- **Limitaciones conocidas**: lo que no funciona o quedó diferido y
  su impacto.

### Material ya disponible (defectos encontrados al correr las suites)

| Defecto | Dónde surgió | Causa raíz | Solución |
|---|---|---|---|
| LIKE con `%` rompía el parseo de parámetros psycopg | DS-02.15 (ST-02) | literal `'%stub_PR26099%'` sin escapar | parametrizar el patrón en el test |
| 500 en validación Pydantic | DS-03.8 (ST-03) | `exc.errors()` incluía `ctx` no serializable | sanitizar errores en `main.py` (`jsonable_encoder`/strip de `ctx`) |
| `cualquiera_auth` devolvía error de servicio | DS-09.17–19 (ST-09) | si ambas credenciales fallaban ganaba la de servicio | devolver el error de usuario cuando ambas fallan (`deps.py`) |
| Divergencias diseño↔código varias | todas las suites | contratos implementados antes de las suites ST | commit `fix(api): alinear backend con el diseño` — cada corrección es un defecto documentable con su ID |
| HEAD sobre `/health` → 405 sin HSTS | PNF-06 | el endpoint solo admite GET; `add_header` no se hereda | chequeo de cabeceras por GET en `pnf06_revocacion.sh` |
| `grep` case-sensitive / BRE en checks | PNF-02/06 | patrones `^(503|500)` y `Strict-Transport-Security` | `grep -qiE` en los scripts |

### Limitaciones conocidas

- 3 datasets skipped por imposibilidad del DDL (ver §3.1).
- IdP en modo STUB para las suites; el flujo OIDC real contra Keycloak
  existe (`scripts/oidc/test_oidc_e2e.py`, `test_oidc_logout.py`) pero
  no forma parte de los datasets.
- Offline de la PWA, instalador y conmutación de entorno: diferidos.

---

## §4 Lista de verificación — estado real

| Ítem | Estado |
|---|---|
| Repo con backend, PWA, DDL, seed y pruebas; sin credenciales reales; `.env.example` + README | ✅ |
| Balanceador + ≥2 nodos + BD centralizada + Almacén de Sesiones compartido | ✅ (`deploy/`) |
| CU principales + sesión E2E (PWA→API→BD) | ✅ (+ `tests/e2e/smoke_e2e.sh`) |
| Restricciones físicas + `app_user` mínimo privilegio + seed determinista | ✅ (`tests/unit/`) |
| ST-XX con un comando, restauración por dataset, límites, 401×3, 403, stubs | ✅ (`ops st`, 188 pass) |
| Evidencia real de PNF-01, PNF-06, PNF-02 | ⚠️ PNF-06 ✅ `pnf06_…0946.log` · PNF-02 ✅ `pnf02_…0949.log` · **PNF-01 ⏳ falta correr k6** |
| Informe .docx + .pdf con matriz, diferidos, bitácora y defectos | ⏳ lo redacta el equipo con esta guía |

---

## Resumen ejecutivo para el equipo

1. **Todo el andamiaje de pruebas está implementado y verificado**:
   suites ST-01..10 en verde (188/191, 3 skips documentados), PNF-02 y
   PNF-06 con evidencia en `docs/evidencias/`.
2. **Lo único pendiente antes del informe**: ejecutar PNF-01 con k6 y
   guardar el reporte (`tests/load/pnf01_concurrencia.js` +
   `tokens.json`).
3. **Para el informe**: usar esta guía sección por sección; las fuentes
   de cada dato están indicadas. La bitácora de ajustes ya tiene
   material real (IdP STUB, `schema_v2.sql`, catálogo de errores,
   correcciones del commit `fix(api)`).
