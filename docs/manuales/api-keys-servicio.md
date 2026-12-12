# Manual — API keys de servicio (`svc_*`)

> Para quién: el integrante del equipo que **crea, entrega, rota o revoca**
> las credenciales de servicio que los sistemas externos (Colecturía,
> Biblioteca, Proceso de grado) usan para consumir nuestras APIs ofrecidas
> INT-03/05/08.
>
> Relacionados: contrato de las APIs en
> [`apis-ofrecidas.md`](apis-ofrecidas.md) · política de secretos en
> [`../politicas/credenciales-secretos.md`](../politicas/credenciales-secretos.md) ·
> monitor CRUD en [`../procedimientos/16-monitor-crud.md`](../procedimientos/16-monitor-crud.md).

## 1. Qué es una credencial `svc_*`

Es un **token Bearer de servicio a servicio**: la llave que un sistema externo
presenta en `Authorization: Bearer <svc_...>` para llamar a
`/api/v1/estudiantes/{id}/cuota-mensual`, `/datos-academicos` y
`/carnes/{codigo}/vigencia`. Biblioteca también usa la misma credencial para
`/carnes/{codigo}/verificacion`.

| Aspecto | Detalle |
|---|---|
| Formato | `svc_<nombre>_<sufijo>` — ej. `svc_colecturia_test_aB3xK9mPqR` |
| `<nombre>` | Identifica al consumidor; **aparece en bitácora** como `servicio_nombre`. Usar el nombre del sistema (`colecturia`, `biblioteca`, `proceso_grado`) + ambiente si aplica (`_test`, `_prod`) |
| `<sufijo>` | Aleatorio criptográfico (`secrets.token_urlsafe(12)` ≈ 16 chars). Nunca secuencial ni reutilizado |
| En claro | Solo en `database/secrets/service_credentials.local.txt` (gitignored, chmod 600) y en `secrets/credenciales.md` (gitignored). **Se entrega al grupo por canal privado, una sola vez** |
| En la BD | **Solo el hash Argon2id** en `clientes_servicio.credencial_hash` — la clave en plano nunca toca la base |
| Validación | `deps.servicio_actual` (`backend/app/core/deps.py` ~línea 120): compara el Bearer recibido contra el hash de cada fila `activo=true` con `PasswordHasher.verify` |
| Vigencia | Mientras la fila exista con `activo=true`. No expira por tiempo |

> Las `svc_*` **solo sirven para las APIs ofrecidas** (`servicio_actual`) y,
> para Biblioteca, `/carnes/{codigo}/verificacion` (`cualquiera_auth`).
> No autentican usuarios: en endpoints de usuario (`usuario_actual`) dan
> `401 ERR_NO_AUTENTICADO`.

## 2. Vías de creación

Hay tres caminos. Usar el que aplique:

| Vía | Cuándo | Qué genera |
|---|---|---|
| **A. Seed** | Las 3 credenciales estándar de prueba (`colecturia_test`, `biblioteca_test`, `proceso_grado_test`) | Todas a la vez + archivo de claves |
| **B. Monitor CRUD** | Una credencial nueva sin re-sembrar (p.ej. `proceso_grado_prod`, un sistema extra) | Una fila en `clientes_servicio` |
| **C. SQL/script** | Automatización o cuando no hay monitor | INSERT directo con hash |

### 2.1 Vía A — Seed (credenciales estándar)

El seed crea las 3 filas y escribe las claves en claro en
`database/secrets/service_credentials.local.txt`:

```bash
cd database/seed
APP_ENTORNO=PRUEBAS \
SEED_DATABASE_URL=postgresql://tpi115:<clave-migrador>@localhost:5432/tpi115 \
python seed_data_v2.py
# opcional: TPI_SERVICIO_SUFijo=fijo123  → sufijo determinista (sin él, aleatorio por ejecución)
```

Salida en `database/secrets/service_credentials.local.txt`:

```text
colecturia_test=svc_colecturia_test_<sufijo>
biblioteca_test=svc_biblioteca_test_<sufijo>
proceso_grado_test=svc_proceso_grado_test_<sufijo>
servicio_revocado_test=svc_servicio_revocado_test_<sufijo> (activo=false)
```

> ⚠️ **El seed hace `TRUNCATE` de `clientes_servicio`** (línea ~615): cada
> ejecución **borra todas las credenciales** — incluidas las creadas por las
> vías B/C — y **rota las 3 estándar** con un sufijo nuevo (salvo que fijes
> `TPI_SERVICIO_SUFijo`). Re-sembrar = repartir las claves de nuevo.

### 2.2 Vía B — Monitor CRUD (credencial individual)

Para una credencial nueva sin tocar el seed (p.ej. producción o un cuarto
sistema). Requiere el monitor arriba (proc. 16):

1. **Generar la clave y su hash** — ver §3.
2. Abrir `http://localhost:8090` → menú **Clientes de servicio**
   (grupo *Integración*).
3. **`+ Nueva fila`** y llenar:
   - `nombre` — ej. `proceso_grado_prod` (reconocible en bitácora).
   - `credencial_hash` — **pegar el hash Argon2id del paso 1** (nunca la
     clave en plano).
   - `activo` — ✓.
4. **Guardar**. La fila aparece en la tabla.
5. **Anotar la clave en claro** en `secrets/credenciales.md` (gitignored) y
   entregarla al grupo (§4).

> El monitor usa la credencial de **migrador** (`tpi115`) porque `app_user`
> no tiene INSERT/UPDATE sobre `clientes_servicio` — por diseño (RN-21).

### 2.3 Vía C — SQL/script directo

```sql
-- 1. Generar clave + hash fuera de la BD (ver §3)
-- 2. Insertar (usuario migrador tpi115, NO app_user):
INSERT INTO clientes_servicio (nombre, credencial_hash, activo)
VALUES ('miapp_prod', '<hash-argon2id>', true);
```

Equivalente con el hasheador del propio seed (desde `backend/` o donde esté
`argon2-cffi` instalado):

```bash
python -c "
from argon2 import PasswordHasher
print(PasswordHasher().hash('svc_miapp_<sufijo_aleatorio>'))"
```

> Cualquier hash **Argon2id** sirve: `PasswordHasher.verify` lee los
> parámetros del propio hash, no tienen que coincidir con los del seed
> (`time_cost=3, memory_cost=65536, parallelism=2`).

## 3. Generar la clave y su hash (paso a paso)

```bash
# 1) La clave en claro — UN SOLO uso: se entrega y se guarda, nunca se
#    puede recuperar (en la BD solo vive el hash).
python -c "import secrets; print('svc_miapp_' + secrets.token_urlsafe(12))"
# → svc_miapp_xK9fQ2mZpLw8RtYu

# 2) El hash Argon2id de ESA clave exacta (copiar la salida completa,
#    empieza por $argon2id$):
python -c "from argon2 import PasswordHasher; print(PasswordHasher().hash('svc_miapp_xK9fQ2mZpLw8RtYu'))"
# → $argon2id$v=19$m=65536,t=3,p=4$...
```

- Si `python` local no tiene `argon2-cffi`, correrlo dentro del contenedor:
  `docker compose -f deploy/docker-compose.yml exec app1 python -c "..."`.
- La clave del paso 1 es la que se entrega; el hash del paso 2 es lo único
  que va a la BD o al monitor.

## 4. Entrega al grupo consumidor

Por **canal privado del equipo** (nunca repo, issues ni docs):

1. La clave `svc_...` en claro (una sola vez — no se puede regenerar, solo
   rotar).
2. La URL base de la API: **`https://registro.campus.dpdns.org:8443/api/v1`**
   (oficial, cert válido) o fallback `https://10.77.2.10:9443/api/v1`
   (VPN directa, cert interno — requiere `-k`/CA mkcert en clientes).
3. El contrato de lo que consumen — manual
   [`apis-ofrecidas.md`](apis-ofrecidas.md) (se les puede entregar impreso
   o por el canal privado).
4. Un identificador/código de prueba válido (ver §6 del otro manual).

Anotar en `secrets/credenciales.md`: nombre del servicio, fecha de entrega,
quién la recibió y por qué canal.

## 5. Revocación

Inmediata — no requiere restart ni rebuild:

| Vía | Pasos |
|---|---|
| Monitor | Clientes de servicio → clic en la fila → `activo` desmarcado → Guardar |
| SQL | `UPDATE clientes_servicio SET activo=false WHERE nombre='miapp_prod';` (migrador) |

Efecto: su próximo request con esa clave da
`401 ERR_CREDENCIAL_SERVICIO_INVALIDA`. La fila puede conservarse para
historial o borrarse (no hay FK que lo impida; la bitácora guarda
`actor_servicio_id` histórico).

## 6. Rotación

| Escenario | Procedimiento |
|---|---|
| **Una clave comprometida** | Revocar (§5) → crear nueva con §2.2/§2.3 → entregar → el consumidor cambia su config. Si se quiere cero downtime: crear la nueva **antes** de revocar la vieja |
| **Rotación programada de todas** | Re-ejecutar el seed (rota las 3 estándar + regenera el archivo de claves). ⚠️ Borra credenciales manuales y **todos los datos** — solo en PRUEBAS/DESARROLLO |
| **Un solo hash, misma clave** | No aplica: si la clave se conoce, hay que cambiarla (el hash no es rotativo por sí solo) |

## 7. Verificación

```bash
# Con la clave en claro (del archivo local o la entregada):
SVC="svc_colecturia_test_<sufijo>"
curl -k -H "Authorization: Bearer $SVC" \
  "https://localhost:9443/api/v1/estudiantes/ST24001/cuota-mensual"
# → 200 {"identificador":"ST24001","cuota_mensual":25.0,...}

# Negativo — clave mala o revocada:
curl -k -H "Authorization: Bearer svc_falsa_xxx" \
  "https://localhost:9443/api/v1/estudiantes/ST24001/cuota-mensual"
# → 401 ERR_CREDENCIAL_SERVICIO_INVALIDA

# Trazabilidad — cada consulta queda en bitácora con el nombre del servicio:
curl -k -b cookies_admin.txt "https://localhost:9443/api/v1/bitacora?evento=CUOTA_CONSULTADA"
# → items[].detalle.servicio = "colecturia_test"
```

## 8. Reglas de seguridad (resumen de la política)

- La clave en claro **solo existe** en `database/secrets/service_credentials.local.txt`
  y `secrets/credenciales.md` — ambos gitignored. Nunca en código, docs,
  commits ni capturas.
- Entrega **una sola vez** por canal privado; si se filtra → revocar y
  rotar de inmediato (política §3).
- El nombre del servicio debe ser estable: es lo que aparece en
  `bitacora_auditoria` para auditoría de quién consultó qué.
- `servicio_revocado_test` existe en el seed justamente para probar el
  camino de revocación (`activo=false` → 401).

## 9. Troubleshooting

| Síntoma | Causa | Solución |
|---|---|---|
| `401 ERR_CREDENCIAL_SERVICIO_INVALIDA` con clave "correcta" | Hash mal pegado (espacios/salto de línea), fila `activo=false`, o seed re-ejecutado (rotó todo) | Verificar `credencial_hash` en monitor/BD y `service_credentials.local.txt` por fecha |
| `401 ERR_NO_AUTENTICADO` (no `CREDENCIAL_SERVICIO_INVALIDA`) | Llamaron a un endpoint de **usuario** con la `svc_` | Las `svc_*` van a las APIs ofrecidas y la de Biblioteca también a `/carnes/.../verificacion` |
| La clave "desapareció" tras re-sembrar | `TRUNCATE` del seed | Esperado — re-sembrar recrea solo las 3 estándar; las manuales hay que recrearlas (§2.2) |
| `nombre` raro en bitácora | Se creó con nombre inconsistente | Renombrar la fila en monitor (el nombre es editable) |
| Monitor no conecta a la BD | `MONITOR_DATABASE_URL` sin usuario migrador o Postgres no publicado | Proc. 16 §1 |
