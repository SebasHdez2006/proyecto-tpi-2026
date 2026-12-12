# Modelo de datos

> Estado: **Aprobado**. Documenta el esquema **implementado**: DDL en
> [`database/schema/schema_v2.sql`](../../database/schema/schema_v2.sql), modelos ORM en
> [`backend/app/models/domain.py`](../../backend/app/models/domain.py), datos de
> prueba en [`database/seed/seed_data_v2.py`](../../database/seed/seed_data_v2.py).

## 1. Diagrama entidad-relación

```mermaid
erDiagram
    TITULARES ||--o| CUENTAS : "tiene (sub del IdP)"
    TITULARES ||--o| DATOS_ACADEMICOS : "1:1 estudiantes"
    TITULARES ||--o{ CITAS_FOTO : "agenda"
    FRANJAS_ATENCION ||--o{ CITAS_FOTO : "cupo"
    TITULARES ||--o{ FOTOGRAFIAS : "fotos"
    CITAS_FOTO ||--o{ FOTOGRAFIAS : "origen presencial"
    FOTOGRAFIAS ||--|| FOTOGRAFIA_ARCHIVOS : "binario 1:1"
    TITULARES ||--o{ CARNES : "emite"
    FOTOGRAFIAS ||--o{ CARNES : "foto usada"
    CARNES ||--o| CARNES : "sustituye a"
    TITULARES ||--o{ CARTAS_EGRESADO : "emite"
    CUENTAS ||--o{ BITACORA_AUDITORIA : "actor"
    CLIENTES_SERVICIO ||--o{ BITACORA_AUDITORIA : "actor"
    CUENTAS ||--o{ TITULARES : "creado_por/modificado_por"
```

| Símbolo | Significado |
|---|---|
| `\|\|--o{` | Uno a muchos |
| `\|\|--o\|` | Uno a uno (opcional) |
| `--` | Relación (la FK está del lado de la "muchos") |

## 2. Tablas

### `titulares` — la persona registrada

Persona física que puede obtener carné/carta. Es el eje del sistema.

| Columna | Tipo | Notas |
|---|---|---|
| `id` | BIGINT PK | |
| `identificador` | VARCHAR(20) UNIQUE | DUI/código institucional — clave natural |
| `tipo` | VARCHAR(20) | `ESTUDIANTE`, `DOCENTE`, `EMPLEADO` (CHECK) — el staff usa `tipo=EMPLEADO` y se distingue por el **rol** de su cuenta |
| `estado` | VARCHAR(20) | `ACTIVO`, `INACTIVO` (CHECK, inicia ACTIVO — RN-01) |
| `nombre_completo`, `fecha_nacimiento`, `telefono`, `correo`, `direccion` | — | Datos del expediente |
| `facultad_codigo` | VARCHAR(20) | Adscripción (RN-24, validada vs catálogo INT-07); obligatoria para todo titular |
| `escuela_codigo` | VARCHAR(20) NULL | Legado/compatibilidad; el catálogo oficial vigente no tiene nivel escuela |
| `carrera_codigo` | VARCHAR(20) NULL | Obligatoria para `ESTUDIANTE`; no aplica a `DOCENTE`/`EMPLEADO` |
| `tipo_carta` | VARCHAR(20) | `NUEVO_INGRESO`, `CONTRATACION` (CHECK) |
| `carta_referencia` | VARCHAR(50) | Referencia del documento de origen |
| `creado_por`, `modificado_por` | FK→cuentas | Auditoría de quién registró |
| `ip_origen` | INET | IP de la petición que creó/modificó |

**Reglas de negocio en constraints** (verificadas por tests ST-11):
- `ck_titular_adscripcion`: `facultad_codigo` siempre requerida; el catálogo
  oficial es de dos niveles: `ESTUDIANTE` exige `carrera_codigo` y no usa
  escuela; `DOCENTE`/`EMPLEADO` requieren solo facultad. La migración mantiene
  una ventana de compatibilidad para filas históricas hasta normalizarlas.
- `ck_titular_tipo_carta`: el `tipo_carta` debe corresponder al tipo
  (`NUEVO_INGRESO` ⇔ `ESTUDIANTE`, `CONTRATACION` ⇔ `DOCENTE`/`EMPLEADO` — RN-03).

### `cuentas` — credenciales de acceso

Vincula el `sub` del IdP con un titular y un rol interno.

| Columna | Tipo | Notas |
|---|---|---|
| `id` | BIGINT PK | |
| `sub` | VARCHAR(255) UNIQUE | Identificador del sujeto en el IdP |
| `titular_id` | FK→titulares UNIQUE NULL | NULL permitido **solo** para `ENCARGADO`/`ADMINISTRADOR` sin expediente (`ck_cuenta_titular`, CU-04/FA-2a) |
| `rol` | VARCHAR(20) | `ESTUDIANTE`, `DOCENTE`, `EMPLEADO`, `ENCARGADO`, `ADMINISTRADOR` (CHECK, RF-01/RN-13) |
| `activa` | BOOLEAN | Baja lógica |
| `ultimo_acceso_en` | TIMESTAMPTZ | Se actualiza en cada login |

### `clientes_servicio` — sistemas externos autorizados

Otros equipos que consumen **nuestras** APIs de servicio (INT-05/08).

| Columna | Tipo | Notas |
|---|---|---|
| `id` | BIGINT PK | |
| `nombre` | VARCHAR(30) UNIQUE | `COLECTURIA`, `BIBLIOTECA`, `PROCESO_GRADO`… |
| `credencial_hash` | VARCHAR(255) | Hash **Argon2id** de la API key (nunca en claro) |
| `activo` | BOOLEAN | Revocación sin borrar |

Solo el usuario migrador puede escribir aquí — `app_user` tiene SELECT pero
no INSERT/UPDATE (probado en ST-16).

### `datos_academicos` — 1:1 con titulares estudiantes

| Columna | Tipo | Notas |
|---|---|---|
| `titular_id` | BIGINT PK + FK | Uno a uno forzado por PK |
| `calidad` | VARCHAR(20) | `ESTUDIANTE`, `EGRESADO`, `GRADUADO` (CHECK, RN-02) |
| `cum` | NUMERIC(3,1) | Coeficiente de unidad media |
| `carrera_finalizada` | BOOLEAN NULL | Requisito de la carta de egresado |
| `cuota_mensual` | NUMERIC(10,2) | Cuota del ciclo |

Reglas: solo titulares `ESTUDIANTE` pueden tener fila (ST-12), una sola por
titular, y los valores están acotados por CHECKs (ST-12 datasets negativos).

### `franjas_atencion` — horarios con cupo

| Columna | Tipo | Notas |
|---|---|---|
| `id` | BIGINT PK | |
| `fecha`, `hora_inicio`, `hora_fin` | DATE/TIME | `uq_franja(fecha,hora_inicio)` |
| `cupo_max`, `cupos_ocupados` | INT | `cupos_ocupados ≤ cupo_max` (CHECK) |
| `activo` | BOOLEAN | Franjas canceladas |

**Concurrencia**: el cupo se descuenta con `UPDATE … WHERE cupos_ocupados <
cupo_max` atómico — dos citas simultáneas sobre el último cupo → una 201 y
otra 409 `ERR_SIN_CUPO` (RN-15, probado por k6 `pnf01_concurrencia.js`).

### `citas_foto` — agenda de atención presencial

| Columna | Tipo | Notas |
|---|---|---|
| `id` | BIGINT PK | |
| `titular_id`, `franja_id` | FK | |
| `estado` | VARCHAR(20) | `CONFIRMADA`, `ATENDIDA`, `CANCELADA`, `NO_ASISTIO` (CHECK) |
| `comprobante` | VARCHAR(20) UNIQUE | Número que muestra el usuario |
| `atendida_en`, `creada_por`, `ip_origen` | — | Auditoría |

Reglas: una sola cita `CONFIRMADA` por titular (índice único parcial
`uq_cita_confirmada_titular`), una cita por (titular,franja), FK a franja
existente. Al reservar una cita nueva, las `CONFIRMADA` cuya franja ya
pasó pasan a `NO_ASISTIO` para liberar el índice único (RN-15).

### `fotografias` — metadatos de la foto

| Columna | Tipo | Notas |
|---|---|---|
| `id` | BIGINT PK | |
| `titular_id`, `cita_id` | FK NULL | `cita_id` si vino de cita presencial |
| `formato` | VARCHAR(10) | `JPG`, `PNG` (CHECK, RN-14) |
| `tamano_bytes`, `origen` | — | `origen`: `CARGA_PREVIA`, `TOMA_PRESENCIAL` (CHECK, RN-05) |
| `estado` | VARCHAR(20) | `CARGADA`, `CONFIRMADA` (CHECK; `ck_foto_confirmada` exige `confirmada_en` si CONFIRMADA) |
| `es_activa` | BOOLEAN | **Una sola activa por titular** (índice único parcial) |
| `subida_por`, `confirmada_por`, `confirmada_en` | FK→cuentas | Quién subió y quién confirmó presencialmente |

### `fotografia_archivos` — el binario

| Columna | Tipo | Notas |
|---|---|---|
| `fotografia_id` | BIGINT PK + FK CASCADE | 1:1 con `fotografias` |
| `contenido` | BYTEA (LargeBinary) | La imagen en sí |
| `checksum_sha256` | CHAR(64) | Integridad del archivo |

El binario vive **en la BD** (no en filesystem ni object storage): una sola
transacción cubre metadatos+archivo, y el CASCADE borra ambos juntos.

### `carnes` — carnet institucional emitido

| Columna | Tipo | Notas |
|---|---|---|
| `id` | BIGINT PK | |
| `codigo` | VARCHAR(10) UNIQUE | `^[A-Z]{2}[0-9]{5}$` — 2 letras + 5 dígitos aleatorios (`secrets`, reintenta hasta único) |
| `titular_id`, `fotografia_id` | FK | Titular + foto usada (RESTRICT: no se borra lo emitido) |
| `tipo_tramite` | VARCHAR(20) | `EMISION`, `RENOVACION` (CHECK, RN-06) |
| `estado` | VARCHAR(20) | `EMITIDO`, `SUSTITUIDO`, `ANULADO` (CHECK, AJ-10) |
| `sustituido_por` | FK→carnes NULL | `ck_carne_sustitucion`: SUSTITUIDO ⇔ tiene sustituto |
| `idempotency_key` | UUID UNIQUE NULL | Anti-duplicados en reintentos (AJ-19) |
| `fecha_emision`, `fecha_vencimiento` | — | `ck_carne_vigencia`: vencimiento > emisión; se deriva (RN-16/RN-23) |
| `monto_derecho` | NUMERIC(10,2) | 0.00 primera emisión; 3.00/5.00 renovación según tipo (RN-06/RN-22) |
| `datos_qr` | TEXT | Payload QR v1 firmado HMAC (RN-12/AJ-18) |
| `emitido_por` | FK→cuentas | Quién emitió |

Reglas: **un solo carné `EMITIDO` por titular** (índice único parcial
`uq_carne_emitido_titular`), código único, foto y titular con `ON DELETE
RESTRICT` (no se borra lo emitido), el QR lleva firma HMAC
(`CARNE_QR_HMAC_SECRET`) y la renovación marca el anterior `SUSTITUIDO` en
la misma transacción.

### `cartas_egresado` — carta de egresado

| Columna | Tipo | Notas |
|---|---|---|
| `id` | BIGINT PK | |
| `numero` | VARCHAR(30) UNIQUE | `CE-` + 8 hex aleatorios (`secrets.token_hex(4).upper()`); el DEFAULT de secuencia queda como respaldo |
| `titular_id` | FK | |
| `calidad_al_emitir` | VARCHAR(20) | CHECK `= 'EGRESADO'` fijo — RN-18: solo egresados |
| `cum_al_emitir` | NUMERIC(3,1) | CHECK 7.0–10.0 — snapshot del CUM al emitir (copia, no referencia) |
| `idempotency_key` | UUID UNIQUE NULL | |
| `emitida_por` | FK→cuentas | |

### `bitacora_auditoria` — registro append-only

| Columna | Tipo | Notas |
|---|---|---|
| `id` | BIGINT PK | |
| `creado_en` | TIMESTAMPTZ | |
| `actor_cuenta_id` / `actor_servicio_id` / `actor_sistema` | FK NULL / VARCHAR(60) | Quién hizo la acción (usuario, servicio o proceso del SO — `ck_bitacora_actor`: a lo sumo uno) |
| `evento`, `resultado`, `entidad`, `entidad_id`, `detalle`, `ip_origen`, `request_id` | — | `evento` ∈ catálogo cerrado (`errors.py`); `resultado` ∈ `EXITO`/`RECHAZO`/`ERROR`; `detalle` JSONB; `request_id` correlaciona con `X-Request-Id` de la petición |

**Append-only por trigger**: UPDATE/DELETE están prohibidos a nivel BD
(ST-16 `test_ds_35_16_bitacora_append_only`). Es la bitácora que ve el rol
ADMINISTRADOR en la vista "Bitácora".

### `consumo_api` — registro de consumo HTTP (append-only)

Una fila por petición HTTP atendida por la app, escrita por el middleware
de consumo (`app/main.py`, best-effort: si falla, la petición se sirve
igual). Los healthchecks (`/api/v1/health`, `/api/v1/salud`) no se
registran. La consulta el monitor en su vista "◔ Consumo".

| Columna | Tipo | Notas |
|---|---|---|
| `id` | BIGINT PK | |
| `creado_en` | TIMESTAMPTZ | `now()` por defecto |
| `node_id` | VARCHAR(30) | app1/app2/app3 que atendió |
| `metodo` | VARCHAR(10) | GET/POST/PUT/DELETE… |
| `ruta` | VARCHAR(200) | **plantilla** de la ruta (`/api/v1/titulares/{id}`), no la URL con ids — así agregan bien las consultas |
| `status` | INTEGER | código HTTP devuelto |
| `duracion_ms` | INTEGER NULL | latencia total de la petición |
| `ip_origen` | INET | IP real del cliente (X-Forwarded-For de nginx) |
| `user_agent` | VARCHAR(300) | UA del cliente |
| `request_id` | UUID | correlación con `X-Request-Id`, logs del nodo y `bitacora_auditoria` |

Índices en `creado_en`, `ip_origen` y `ruta`. Grants: `SELECT, INSERT` a
`app_user` (append-only). Se desactiva con `CONSUMO_API_LOG=false`.

## 3. Datos semilla

`database/seed/seed_data_v2.py` (`APP_ENTORNO=PRUEBAS`) genera:

- **~1 500 titulares** (estudiantes/docentes/empleados/encargados) con
  identificadores `ST24xxx`, `DO24xxx`, `EM24xxx`, `EN24xxx`, `EG24xxx`.
- **Cuentas de prueba** mapeadas a subs (ver `stubs_map.json →
  cuentas_idp_pruebas`): `estudiante_test`, `docente_test`, `empleado_test`,
  `encargado_test`, `admin_test`, `staff_test` (sin titular), más 40 cuentas
  `estudiante_load_XX` para las pruebas de carga.
- **Franjas de atención** con escenarios fijos (vacía, con cupo, llena) para
  probar citas.
- **Carnés y cartas** en varios estados (vigente, por vencer, vencido,
  sustituido) para probar verificación y renovaciones.
- **Fotos** en los escenarios relevantes (sin foto, foto pendiente de
  confirmar, foto confirmada).
- **Clientes de servicio** con API keys `svc_<nombre>_<sufijo>` — el hash
  Argon2id va a la BD, la clave en claro solo a
  `database/secrets/service_credentials.local.txt` (gitignored).
- **`stubs_map.json`**: escenarios STUB de Colecturía/Biblioteca por
  identificador (ST24075 deuda matrícula, ST24076 deuda mensualidad,
  ST24077 multa biblioteca, ST24078 timeout).

## 4. Cómo se aplica el esquema

```sh
# 1. Esquema (como usuario migrador tpi115)
psql "$DATABASE_URL" -f database/schema/schema_v2.sql

# 2. Datos de prueba (como app_user o migrador, APP_ENTORNO=PRUEBAS)
APP_ENTORNO=PRUEBAS python database/seed/seed_data_v2.py
```

- `schema_v2.sql` es **idempotente** (`IF NOT EXISTS`, `CREATE OR REPLACE`)
  → se puede re-ejecutar sin romper nada.
- El seed hace TRUNCATE de las tablas de datos → **destructivo**, solo para
  PRUEBAS/DESARROLLO.
- Las migraciones Alembic versionadas viven en `backend/alembic/versions/`:
  `0001_esquema_v2` ejecuta el DDL canónico `schema_v2.sql` (incrustado
  porque la imagen Docker solo copia `backend/`). Para cambios de esquema
  se agrega una nueva revisión; `schema_v2.sql` sigue siendo la referencia
  del modelo.
