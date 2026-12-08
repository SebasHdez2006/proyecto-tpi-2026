# Observabilidad

> Estado: **En revisión**. Qué se puede observar del sistema, dónde están
> las señales y cómo revisarlas. Para fallos activos ver
> [`../procedimientos/06-emergencias.md`](../procedimientos/06-emergencias.md)
> y [`../manuales/riesgos.md`](../manuales/riesgos.md).

## 1. Señales disponibles

| Señal | Endpoint / comando | Qué muestra |
|---|---|---|
| Health de la app | `GET /api/v1/health` | Estado de Redis y PostgreSQL (`ok`/`degraded`) |
| Identidad del nodo | `GET /api/v1/info` | `node_id` (`app1/2/3`) — verifica el balanceo |
| Health de nginx | `GET /nginx-health` | `ok` — el frontal responde |
| OpenAPI | `/api/docs` | Contrato vivo de la API |
| Logs de contenedores | `docker compose logs -f <svc>` | stdout de app/nginx/postgres/redis |
| Estado de contenedores | `docker compose ps` | `healthy`/`running` + healthchecks |
| Logs del host | visor de eventos / `docker desktop` | vpnserver, Docker Desktop |
| Panel CRUD | `http://localhost:8090` (monitor/) | Cuentas, objetos, sync OIDC, tokens k6, **consumo de la API** (vista "◔ Consumo") |
| Consumo de la API | tabla `consumo_api` + `GET /api/consumo/resumen` del monitor | Quién consume el servicio: IP, ruta, método, status, nodo, duración |
| Prueba de carga | `tests/load/nodes.js`, `pnf01_concurrencia.js` (k6) | Distribución por nodo y concurrencia |

## 2. Qué vigilar en operación

| Métrica / señal | Umbral práctico | Dónde |
|---|---|---|
| Rotación de nodos | `/api/v1/info` debe alternar `app1/2/3` | curl repetido |
| Sesión entre nodos | login en un nodo → request válido en otro | cookie compartida vía Redis |
| `/api/v1/health` | siempre `ok`; `degraded` = Redis o Postgres caído | curl |
| Reinicios de contenedores | `restart: unless-stopped` ya activo; `docker compose ps` para ver `Restarting` | compose |
| Disco de volúmenes | `docker system df` — Postgres crece con trámites/fotos | host |
| Memoria Docker Desktop | WSL2: si se satura, los contenedores se vuelven lentos | Docker Desktop |

## 3. Trazabilidad extremo a extremo

- **`X-Request-ID`**: la app genera/propaga un UUID por request en todas
  las respuestas → correlacionar log del cliente ↔ log del contenedor.
  Además se propaga a las llamadas salientes (IdP, Catálogos, Colecturía,
  Biblioteca) vía `X-Request-Id` (`services/request_ctx.py`).
- **`request_id` en errores**: el formato único de error lo incluye —
  pedirlo al usuario reporta el problema exacto.
- **`bitacora_auditoria`**: eventos de negocio (emisiones, consultas a
  externos, cambios de config) con actor, fecha, resultado, `ip_origen` y
  `request_id` (cuando la petición trajo un UUID válido como
  `X-Request-Id`). Consultable por el rol ADMIN (`GET /api/v1/bitacora`) y
  en la vista admin de la PWA.
- **`consumo_api`**: una fila por petición HTTP (la escribe el middleware
  de la app, best-effort) con `node_id`, método, **plantilla de ruta**,
  `status`, `duracion_ms`, `ip_origen` (IP real del cliente vía
  X-Forwarded-For), `user_agent` y `request_id`. Los healthchecks no se
  registran. Responde "quién consume mi servicio": el monitor la agrega en
  su vista "◔ Consumo" (`GET /api/consumo/resumen?horas=N` → top IPs,
  top rutas, por método/nodo/status y serie por hora) y también es
  navegable como tabla append-only en el CRUD. Se desactiva con
  `CONSUMO_API_LOG=false`.

## 4. Pruebas de carga (k6)

| Script | Qué mide | Requisito |
|---|---|---|
| `tests/load/nodes.js` | Distribución del balanceo (hits por nodo) | Stack arriba |
| `tests/load/pnf01_concurrencia.js` | RNF-03/RN-15 bajo concurrencia (30 VUs) | `tests/load/tokens.json` con tokens de las 40 cuentas de carga (monitor los genera) |

Resultados conocidos: [pruebas.md](pruebas.md) §8 y [etapa4-pruebas.md](../curso/etapas/etapa4-pruebas.md) §7.

## 5. Qué NO hay (honesto)

- **No hay APM ni métricas en tiempo real** (Prometheus/Grafana): el
  volumen del proyecto no lo justifica; la observabilidad es por health
  endpoints + logs + bitácora.
- **No hay alertas automáticas**: la operación es manual (equipo del
  grupo revisa); el monitor/ y los runbooks cubren el "qué hacer".
- **No hay SLOs formales**: la disponibilidad objetivo es implícita
  ("que responda durante la defensa"); ver riesgos R1/R2 para los puntos
  únicos de fallo aceptados.
