# Procedimiento 16 — Monitor CRUD: gestión de cuentas y objetos

> Caso: hay que **crear, editar, revisar o borrar cuentas y objetos de la
> base de datos** sin pasar por la app ni depender de las APIs de otros
> grupos. El monitor es un panel web **fuera de la app** pero dentro del
> proyecto (`monitor/`).
>
> **Quién lo usa**: solo el equipo de desarrollo/coordinación — requiere la
> contraseña del usuario **migrador** de Postgres. **No es para usuarios
> finales ni se expone** (ni en internet ni en la VPN).

## 0. Qué es y para qué sirve

```mermaid
flowchart LR
    subgraph monitor["monitor/ — herramienta local"]
        UI["SPA en :8090<br/>(tablas + utilidades)"] --> API["FastAPI /api/*"]
        API --> PG[("PostgreSQL<br/>usuario MIGRADOR")]
        API --> RD[("Redis<br/>sesiones de carga")]
        API --> KC["Keycloak<br/>sync de usuarios oidc.*"]
    end
    UI -.->|"escribe"| PG
    API -.->|"tokens.json"| K6["k6 PNF-01"]
```

- **CRUD genérico** sobre las tablas declaradas en `monitor/tables_config.py`
  (las 12 del esquema). La BD sigue siendo la que manda: constraints, CHECKs
  y triggers rechazan lo inválido y el error se muestra tal cual.
- **Vista ◔ Consumo**: agregados de `consumo_api` — qué IPs y rutas consumen
  la API, con qué frecuencia y latencia (quién usa el servicio, no solo
  auditoría de escrituras).
- **Cuentas OIDC**: lista los usuarios `oidc.*` del IdP y los sincroniza a
  `cuentas`, más alta manual de cualquier cuenta por `sub`.
- **Sesiones de carga**: genera `tests/load/tokens.json` para k6 (PNF-01).
- Sirve para el escenario "los grupos 1 y 3 no responden": permite crear
  titulares, cuentas, citas, carnés de prueba sin que nadie más intervenga.

## 1. Arrancar el monitor

Hay **tres vías**, todas equivalentes (la preferida es la primera):

### Vía recomendada — `ops monitor` (o el launcher / Monitor.bat)

Con el stack Docker arriba (proc. 15/17):

```sh
python scripts/ops.py monitor            # abre el navegador solo
python scripts/ops.py monitor --sin-navegador
```

Equivale al botón **"Panel monitor :8090"** del launcher (pestaña
Operación) y a `scripts/windows/Monitor.bat` (doble clic). Lanza el panel
como contenedor efímero `tpi115-monitor` **dentro de la red `backend`** del
stack: reutiliza la imagen del backend, monta el repo en `/repo`, usa el
usuario migrador para la BD y el Keycloak interno para el sync OIDC.
Publica `127.0.0.1:8090` — no requiere puertos de Postgres/Redis en el host
ni `pip install`. Si ya había un contenedor con ese nombre lo recrea.

Apagarlo: `docker stop tpi115-monitor` (o el botón equivalente si lo
lanzaste desde el launcher).

### Vía manual — `python monitor/app.py`

Útil fuera del stack Docker o con la BD/Redis publicados al host:

```sh
cd "D:\Backup_Sebas\UES\Ciclo 6\TPI115\Proyecto_TPI115_2026"
pip install -r monitor/requirements.txt      # una sola vez

MONITOR_DATABASE_URL=postgresql://tpi115:<clave-migrador>@localhost:5432/tpi115 \
REDIS_URL=redis://localhost:6379/0 \
KC_ADMIN_URL=http://localhost:8081 \
python monitor/app.py
# → http://localhost:8090
```

> **Conexión a la BD**: el compose no publica `5432`/`6379` al host. Opciones:
> - Publicar temporalmente en `deploy/docker-compose.yml`:
>   `ports: ["5432:5432"]` en postgres y `["6379:6379"]` en redis →
>   `docker compose up -d` → conectar como arriba.
> - O correr el monitor dentro de la red Docker (`docker run --network
>   backend -v %CD%:/repo -w /repo monitor python monitor/app.py ...`) —
>   es exactamente lo que hace `ops monitor`.
>
> `MONITOR_DATABASE_URL` admite `SEED_DATABASE_URL`, `ADMIN_DATABASE_URL` o
> `DATABASE_URL` como fallback — pero el usuario debe ser el **migrador**
> (`tpi115`), porque `app_user` no tiene todos los privilegios.

### Variables de entorno

| Variable | Default | Uso |
|---|---|---|
| `MONITOR_DATABASE_URL` | `SEED_`/`ADMIN_`/`DATABASE_URL` | Postgres (usuario migrador) |
| `REDIS_URL` | `redis://localhost:6379/0` | Sesiones de carga |
| `KC_ADMIN_URL` | `http://localhost:8081` | Keycloak para sync OIDC |
| `KC_ADMIN_USER` / `KC_ADMIN_PASSWORD` | `admin`/`admin` | Admin de Keycloak |
| `KC_REALM` | `tpi115` | Realm del IdP |
| `MONITOR_TOKENS_PATH` | `../tests/load/tokens.json` | Salida del generador k6 |
| `MONITOR_PORT` | `8090` | Puerto del panel |

- [ ] `http://localhost:8090` carga la interfaz
- [ ] Arriba a la derecha: `BD ✓ Redis ✓` (si falta alguna, las tablas darán error)
- [ ] `/api/docs` muestra el OpenAPI del monitor (referencia §7)

## 2. Tour de la interfaz

```text
┌────────────────────────────────────────────────────────────┐
│ TPI115 · Monitor          [BD ✓] [Redis ✓]                 │
├──────────────┬─────────────────────────────────────────────┤
│ NEGOCIO      │  [🔍 Buscar…] [+ Nueva fila] [↻]   1,505 filas│
│  Titulares   │ ┌─────────────────────────────────────────┐ │
│  Cuentas     │ │ id │ identificador │ tipo │ estado │ …  │ │
│  Datos acad. │ │  1 │ ST24001       │ …    │ ACTIVO │    │ │
│  Franjas     │ └─────────────────────────────────────────┘ │
│  Citas foto  │              ‹ Anterior  pág. 1/31  Siguiente ›│
│  Fotografías │                                             │
│  Archivos foto│                                             │
│ DOCUMENTOS   │                                             │
│  Carnés      │                                             │
│  Cartas      │                                             │
│ INTEGRACIÓN  │                                             │
│  Clientes    │                                             │
│ AUDITORÍA    │                                             │
│  Bitácora    │                                             │
│ CONSUMO      │                                             │
│  Consumo API │                                             │
│ ◔ Consumo    │  ← vista agregada (KPIs, top IPs/rutas)      │
│ ⚙ Utilidades │                                             │
└──────────────┴─────────────────────────────────────────────┘
```

- **Menú izquierdo**: tablas agrupadas (Negocio / Documentos / Integración /
  Auditoría / Consumo) + las vistas especiales **◔ Consumo** (agregados de
  `consumo_api`) y **⚙ Utilidades**.
- **Buscador**: filtra por ILIKE en las columnas configuradas por tabla
  (ej. cuentas busca por `sub`; titulares por identificador/nombre/correo).
- **Paginación**: 50 filas por página, `‹ ›` para navegar.
- **Clic en cualquier fila** → abre el modal de edición.
- **`+ Nueva fila`** → mismo modal vacío (solo en tablas insertables).

### Convenciones de la tabla

| Marca | Significado |
|---|---|
| `🔒` en el modal | Columna de solo lectura (auditoría, derivados, secretos) |
| `etiqueta (#id)` | Valor de FK resuelto a texto legible (ej. titular, cuenta) |
| `select` | Desplegable con los valores del CHECK de la tabla |
| `—` | NULL |

### Tablas: qué se puede hacer

| Tabla | Ver | Crear | Editar | Borrar |
|---|:-:|:-:|:-:|:-:|
| Titulares | ✓ | ✓ | ✓ | ✓ |
| **Cuentas** | ✓ | ✓ | ✓ | ✓ |
| Datos académicos | ✓ | ✓ | ✓ | ✓ |
| Franjas de atención | ✓ | ✓ | ✓ | ✓ |
| Citas de foto | ✓ | ✓ | ✓ | ✓ |
| Fotografías (meta) | ✓ | ✓ | ✓ | ✓ |
| Archivos de foto (meta) | ✓ | — | — | — |
| Carnés | ✓ | ✓ | ✓ | ✓ |
| Cartas de egresado | ✓ | — | — | — (append-only) |
| Clientes de servicio | ✓ | ✓ | ✓ | ✓ |
| Bitácora de auditoría | ✓ | — | — | — (append-only) |
| Consumo de la API | ✓ | — | — | — (append-only) |

> `cartas_egresado`, `bitacora_auditoria` y `consumo_api` son append-only por
> regla de negocio (RN/RF) — solo se consultan. `fotografia_archivos` muestra
> solo metadatos (`fotografia_id`, tamaño, checksum) para no exponer el
> BYTEA.

### Vista ◔ Consumo — quién consume la API

El backend registra cada petición en `consumo_api` (middleware
`consumo_middleware`, ver `docs/tecnico/observabilidad.md` §3). La vista
◔ Consumo la agrega para responder "¿quién usa mi servicio?":

- **KPIs**: total de peticiones, IPs y rutas distintas en la ventana
  (selector 1 h / 6 h / 24 h / 7 d).
- **Top IPs clientes**: qué equipos (`10.77.x.x` por la VPN) pegan más —
  con método, peticiones, errores y última actividad.
- **Top rutas**: endpoints más consumidos con errores y latencia media.
- **Distribuciones**: por método HTTP, nodo (`app1/2/3`), status y hora.
- **Bruto**: últimas 50 peticiones (ruta plantilla, status, duración, IP,
  user-agent).

Datos frescos con **↻ Actualizar**. La tabla `consumo_api` también es
navegable en el CRUD (grupo Consumo) para búsquedas por IP/ruta/user-agent.

## 3. CRUD paso a paso

### 3.1 Crear una fila (ejemplo: una cuenta)

1. Menú → **Cuentas** (grupo Negocio).
2. Click **`+ Nueva fila`** (arriba a la derecha).
3. Se abre el modal con todos los campos editables:
   - `sub` *(texto)* — el identificador único del IdP (UUID real, o un alias
     de pruebas como `estudiante_load_0001`). **Obligatorio y único.**
   - `titular_id` *(FK)* — selector con `identificador — nombre (#id)` de
     titulares. **Obligatorio** para roles ESTUDIANTE/DOCENTE/EMPLEADO;
     opcional (puede quedar `—`) para ENCARGADO/ADMINISTRADOR
     (`ck_cuenta_titular`).
   - `rol` *(select)* — `ESTUDIANTE` / `DOCENTE` / `EMPLEADO` / `ENCARGADO` /
     `ADMINISTRADOR`.
   - `activa` *(checkbox)* — ✓ = puede autenticarse.
   - El resto (`id`, `ultimo_acceso_en`, `creado_en`, `modificado_en`,
     `ip_origen`) viene `🔒` bloqueado — lo llena la app/BD.
4. Llenar y **Guardar**.
   - Éxito → toast "Guardado" y la fila aparece en la tabla.
   - Error → toast rojo con el mensaje de PostgreSQL (ej. `duplicate key
     value violates unique constraint` si el `sub` ya existe → usa el
     editor sobre la fila existente o el sync OIDC).

### 3.2 Editar una fila

1. Buscar la fila (ej. en Cuentas escribir parte del `sub` en el buscador).
2. **Clic en la fila** → modal con los valores actuales.
3. Cambiar solo lo necesario (los `🔒` no se pueden tocar).
4. **Guardar** → `PUT` a la API; si la BD rechaza (CHECK/FK), el toast
   muestra el motivo.

Casos típicos de edición:
- `cuentas.activa` → desmarcar para suspender un acceso sin borrarlo.
- `cuentas.rol` → corregir el rol (ojo: cambia lo que ve en la app).
- `titulares.estado` → `INACTIVO` para dar de baja.
- `franjas_atencion.cupo_max` / `cupos_ocupados` → ajustar cupos de prueba
  (respeta `0 <= ocupados <= max` — la BD lo exige).
- `clientes_servicio.activo` → revocar una credencial de servicio.

### 3.3 Eliminar una fila

1. Abrir la fila (clic) → botón rojo **Eliminar** (abajo a la izquierda del
   modal; solo aparece en tablas `deletable`).
2. Confirmar el diálogo del navegador.
3. La fila se borra (`DELETE`).

> **Cuidado con las FK `ON DELETE RESTRICT`**: no se puede borrar un
> titular que tenga cuentas/citas/carnés — Postgres responde 422 con
> `violates foreign key constraint` y el toast lo muestra. Para "borrar" un
> titular en la práctica se usa `estado = INACTIVO` + `cuentas.activa`
> desmarcada, no DELETE.

### 3.4 Flujo completo de ejemplo: dar de alta un usuario nuevo

Cuando llega un usuario de prueba del IdP (o se crea uno en Keycloak):

```text
1. Obtener el sub (UUID) del usuario:
   - Keycloak admin → Users → clic en el usuario → ID (copiar)
   - o en el monitor: ⚙ Utilidades → "Listar usuarios del IdP" (solo ve
     los del realm configurado KC_REALM)

2. Si el usuario es ESTUDIANTE/DOCENTE/EMPLEADO necesita titular:
   monitor → Titulares → verificar que existe el suyo
   (ej. identificador ST24001) — si no, crearlo primero (§3.1 con tabla
   Titulares: identificador, tipo, nombre_completo, facultad_codigo,
   tipo_carta, carta_referencia son obligatorios, y según `ck_titular_adscripcion`:
   `escuela_codigo` para DOCENTE/EMPLEADO; `escuela_codigo` **o**
   `carrera_codigo` para ESTUDIANTE).

3. monitor → Cuentas → + Nueva fila:
   sub=<UUID> · titular_id=<el suyo> · rol=<el suyo> · activa=✓

4. Probar login: la app con ese usuario del IdP debe entrar.
```

> Si el usuario viene del IdP local y su username es `oidc.<rol>`, el
> **sync OIDC** (§4.1) hace los pasos 2–3 automático.

## 4. Utilidades (`⚙ Utilidades`)

### 4.1 Cuentas OIDC — sincronizar usuarios del IdP

Para usuarios del IdP configurado. El Keycloak local solo aplica al respaldo
INTRANET; las cuatro cuentas Campus activas del despliegue INTERNET se
reconciliaron mediante el procedimiento privado de identidad y no deben
reemplazarse con el mapeo genérico del monitor.

1. **"Listar usuarios del IdP"** → tabla con `username`, `sub`, rol
   esperado, titular sugerido y si ya tiene cuenta en la BD.
   - `sin cuenta` = falta el INSERT → botón **"Sincronizar cuentas"**.
   - `cuenta (rol) (inactiva)` = existe pero apagada → el sync la reactiva.
2. **"Sincronizar cuentas"** → upsert por `sub`:
   - Crea las que falten, actualiza `rol`/`titular_id`/`activa` de las
     existentes.
   - Mapeo automático: `oidc.estudiante`→ESTUDIANTE+`OIDCEST01`,
     `oidc.docente`→DOCENTE+`DO24001`, `oidc.empleado`→EMPLEADO+`EM24001`,
     `oidc.encargado`→ENCARGADO (sin titular), `oidc.admin`→ADMINISTRADOR.
   - Los `oidc.*` que no calzan en el mapeo salen en **omitidas** con el
     motivo — revísalos y créalos a mano si aplica.
3. **Alta manual de cuenta**: `sub` + `rol` + `titular_identificador`
   (opcional para ENCARGADO/ADMIN). Equivale al INSERT de §3.1 pero sin
   abrir el CRUD.

> El sync consulta una **Admin API compatible con Keycloak** — necesita
> `KC_ADMIN_URL` alcanzable y credenciales privadas. En Campus, si el grupo
> de identidad no entrega esa API, no usar este sync: mantener la
> reconciliación privada por `issuer + sub` y no copiar valores a logs.

### 4.2 Sesiones de carga (PNF-01) — generar `tokens.json`

Genera una sesión Redis `{sid}` por cada cuenta `estudiante_load_*` activa
y escribe `tests/load/tokens.json` para k6:

1. ⚙ Utilidades → **Sesiones de carga (PNF-01)**.
2. Ajustar **TTL (horas)** si hace falta (default 8).
3. **"Generar tokens.json"** → respuesta con nº de sesiones y ruta del
   archivo.
4. Ejecutar la prueba:
   ```sh
   # oficial (recomendado — cert válido, atraviesa el proxy del ecosistema):
   k6 run -e BASE_URL=https://registro.campus.dpdns.org:8443 tests/load/pnf01_concurrencia.js
   # fallback directo VPN:
   k6 run -e BASE_URL=https://10.77.2.10:9443 tests/load/pnf01_concurrencia.js
   ```

> Requiere las 40 cuentas `estudiante_load_*` del seed (activas) y Redis
> accesible. `tokens.json` está gitignored — son sesiones vivas.
> Las sesiones expiran con el TTL; regenerar antes de cada corrida larga.

## 5. Errores frecuentes y qué significan

| Toast / síntoma | Causa | Solución |
|---|---|---|
| `duplicate key value violates unique constraint` | `sub`/`identificador`/`codigo` ya existe | Editar la fila existente o buscarla primero |
| `violates foreign key constraint` | FK apunta a id inexistente o hay hijas con RESTRICT | Verificar el selector FK; para DELETE con hijas → INACTIVO en vez de borrar |
| `new row violates check constraint` | Valor fuera del dominio (ej. rol inventado, cupos_ocupados > cupo_max) | Usar los valores del select; la BD no admite otros |
| `null value in column ... violates not-null` | Falta un campo obligatorio | Revisar campos sin `🔒` que quedaron vacíos |
| `La base rechazó el INSERT: …` | Cualquier rechazo de Postgres | El mensaje dice la constraint — leerla |
| `Keycloak no responde` (utilidad OIDC) | IdP apagado o `KC_ADMIN_URL` mal | Levantar perfil `idp` o corregir env |
| `no hay cuentas de carga` | Seed sin correr o cuentas inactivas | Re-sembrar (`APP_ENTORNO=PRUEBAS`) o revisar `activa` |
| Tabla vacía / error de conexión | `MONITOR_DATABASE_URL` mal o Postgres inalcanzable | Ver §1 — health debe decir `BD ✓` |

## 6. Reglas de seguridad del monitor

- **Credencial migrador**: usa `tpi115` (dueño del esquema) porque necesita
  INSERT/UPDATE/DELETE que `app_user` no tiene. Guárdala en
  `secrets/credenciales.md`, nunca en el repo ni en capturas.
- **No exponer**: corre en `127.0.0.1:8090` (loopback). Ni `ops monitor`
  ni la vía manual deben publicar el puerto en otra interfaz ni montarlo en
  nginx — bypasea toda la autenticación de la app.
- **Append-only respetado**: el monitor no ofrece crear/editar/borrar en
  `bitacora_auditoria`, `cartas_egresado` ni `consumo_api` — igual que la
  app.
- **Secretos no editables por accidente**: `credencial_hash`, `datos_qr`,
  `comprobante`, `ip_origen` y campos de auditoría vienen `🔒` salvo donde
  la alta manual lo requiere (`credencial_hash`, `datos_qr` son editables
  para poder crear filas de prueba — pegar un hash Argon2 válido, nunca
  la clave en plano).

## 7. Referencia de la API (para scriptear)

Swagger interactivo en `http://localhost:8090/api/docs`. Endpoints:

| Método | Ruta | Uso |
|---|---|---|
| GET | `/api/meta` | Tablas, columnas, flags (insertable/deletable/custom) |
| GET | `/api/health` | Estado BD + Redis |
| GET | `/api/stats` | Conteo de filas por tabla |
| GET | `/api/refs/{ref}` | Opciones `{id,label}` para FKs (`titulares`, `cuentas`, `franjas_atencion`, `citas_foto`, `fotografias`, `carnes`, `clientes_servicio`) |
| GET | `/api/tables/{t}/rows?q=&page=&size=` | Listar (q = búsqueda ILIKE) |
| GET/POST | `/api/tables/{t}/rows` | Ver una / crear |
| PUT/DELETE | `/api/tables/{t}/rows/{pk}` | Editar / borrar |
| GET | `/api/tables/fotografia_archivos/custom/foto_archivos` | Metadatos de blobs |
| GET/POST | `/api/util/oidc/users` · `/api/util/oidc/sync` | Listar IdP / sincronizar cuentas |
| POST | `/api/util/cuentas` | Alta manual `{sub, rol, titular_identificador?, activa?}` |
| GET/POST | `/api/util/load_accounts` · `/api/util/load_sessions` | Cuentas de carga / generar tokens.json |
| GET | `/api/util/tokens` | Descargar tokens.json actual |
| GET | `/api/consumo/resumen?horas=N` | Agregados de consumo (24 por defecto, máx. 168) — alimenta la vista ◔ Consumo |

```sh
# Ejemplo: crear cuenta por API (curl)
curl -X POST http://localhost:8090/api/util/cuentas \
  -H "Content-Type: application/json" \
  -d '{"sub":"<uuid-keycloak>","rol":"ESTUDIANTE","titular_identificador":"ST24001"}'

# Listar cuentas que contienen "load"
curl "http://localhost:8090/api/tables/cuentas/rows?q=load&size=50"
```

## 8. Checklist rápido

- [ ] `ops monitor` (o launcher / `Monitor.bat`) → `http://localhost:8090` → `BD ✓ Redis ✓`
- [ ] (Alternativa) `MONITOR_DATABASE_URL` con usuario **migrador** + `REDIS_URL` → `python monitor/app.py`
- [ ] Crear cuenta: Cuentas → `+ Nueva fila` → sub+titular+rol+activa → Guardar
- [ ] Editar: clic en fila → cambiar → Guardar
- [ ] Borrar: clic en fila → Eliminar → confirmar (solo donde `deletable`)
- [ ] OIDC: ⚙ Utilidades → Listar → Sincronizar (o alta manual)
- [ ] Carga: ⚙ Utilidades → Generar tokens.json → `k6 run …`
- [ ] ◔ Consumo → revisar top IPs/rutas (quién consume la API)
- [ ] Apagar el monitor al terminar (`docker stop tpi115-monitor` o `Ctrl+C` en la vía manual) — no dejarlo expuesto
