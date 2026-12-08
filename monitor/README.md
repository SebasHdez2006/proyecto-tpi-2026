# Monitor TPI115

Panel CRUD **fuera de la app** pero dentro del proyecto: sirve para crear,
revisar y depurar cuentas y objetos de la base de datos sin depender de la
app ni de los otros grupos (útil mientras los equipos 1 y 3 no respondan).

## Qué hace

- **CRUD genérico** sobre las tablas declaradas en `tables_config.py`
  (titulares, cuentas, datos académicos, franjas, citas, fotos-meta, carnés,
  cartas, clientes de servicio, bitácora, consumo). Las tablas append-only
  (`bitacora_auditoria`, `cartas_egresado`, `consumo_api`) son de solo
  lectura, igual que `fotografia_archivos` (solo metadatos: tamaño +
  checksum, nunca el BYTEA).
- **Cuentas OIDC**: lista los usuarios `oidc.*` del IdP (Keycloak admin API)
  y los sincroniza a `cuentas` (`POST /api/util/oidc/sync`), más alta manual.
- **Sesiones de carga PNF-01**: crea sesiones `{sid}` en Redis para las 40
  cuentas `estudiante_load_*` y escribe `tests/load/tokens.json` — lo que
  necesita `tests/load/pnf01_concurrencia.js` para k6.
- **Consumo de la API** (vista "◔ Consumo"): agregados sobre `consumo_api`
  — top IPs clientes, top rutas, peticiones por método/nodo/status/hora —
  más las últimas peticiones en bruto. `consumo_api` la llena el middleware
  de la app (una fila por request; ver `docs/tecnico/observabilidad.md`).

## Ejecutar

**La forma fácil** (stack Docker arriba):

```sh
python scripts/ops.py monitor          # → http://localhost:8090 (+abre el navegador)
scripts\windows\Monitor.bat            # lo mismo con doble clic
```

Lanza un contenedor efímero `tpi115-monitor` en la red `backend` del stack
(reutiliza la imagen del backend y monta el repo en `/repo`), con la URL del
usuario **migrador** — el CRUD completo funciona. Para detenerlo:
`docker stop tpi115-monitor`.

**A mano** (sin Docker, contra un Postgres/Redis accesibles):

```sh
pip install -r monitor/requirements.txt

MONITOR_DATABASE_URL=postgresql://tpi115:<clave>@localhost:5432/tpi115 \
REDIS_URL=redis://localhost:6379/0 \
python monitor/app.py            # → http://localhost:8090
```

> `MONITOR_DATABASE_URL` admite el usuario **migrador** (`tpi115`): el monitor
> hace INSERT/UPDATE/DELETE que `app_user` no tiene permitido por diseño.
> Es una herramienta de soporte — no exponerla en internet ni en la VPN.

## Variables de entorno

| Variable | Default | Uso |
|---|---|---|
| `MONITOR_DATABASE_URL` | `SEED_`/`ADMIN_`/`DATABASE_URL` | Conexión a Postgres |
| `REDIS_URL` | `redis://localhost:6379/0` | Sesiones de carga |
| `KC_ADMIN_URL` | `http://localhost:8081` | Keycloak (sync OIDC) |
| `KC_ADMIN_USER` / `KC_ADMIN_PASSWORD` | `admin`/`admin` | Admin de Keycloak |
| `KC_REALM` | `tpi115` | Realm del IdP |
| `MONITOR_TOKENS_PATH` | `../tests/load/tokens.json` | Salida del generador k6 |
| `MONITOR_PORT` | `8090` | Puerto del panel |

## Notas

- Las FK se muestran como `etiqueta (#id)` y se editan con un selector.
- Los errores de constraints/CHECK de PostgreSQL se muestran tal cual —
  el monitor no reimplementa las RN; la BD sigue siendo la que manda.
- `tokens.json` está gitignored (lleva ids de sesión vivos).
