# Procedimiento 09 — Respaldo y restauración de datos

> Caso: quieres guardar el estado de la base de datos, o restaurarlo si se
> pierde/corrompe. Este manual cubre qué respaldar y cómo.
>
> **Camino corto (automatizado, proc. 20 §4):**
>
> ```sh
> python scripts/ops.py backup              # dump + .env + secretos + certs, rota a 14
> python scripts/ops.py restore ultimo --si # con respaldo de seguridad previo
> ```
>
> También en el launcher (pestaña **Operación**) y como tarea diaria de
> Windows (`scripts/windows/Instalar-Tareas.bat`). Lo que sigue es el
> procedimiento manual equivalente, útil para entender o si Python no está.

## 0. Qué hay que respaldar

| Qué | Dónde vive | Crítico | Cómo se pierde |
|---|---|---|---|
| **PostgreSQL** (todo el estado) | volumen `deploy_postgres-data` | ⭐ SÍ | `down -v`, borrado del volumen, corrupción |
| **Redis** (sesiones, rate limit) | volumen `deploy_redis-data` | No | `down -v` — solo sesiones (se recrean al loguear) |
| **stubs_map.json** | `database/` (git) + regenerable por seed | No | Se regenera con el seed |
| **Código/config** | git (`origin/main`) | ⭐ SÍ | Ya está en GitHub |
| **`.env` / secretos** | `deploy/env/.env`, `deploy/.env`, `database/secrets/` | ⭐ SÍ | gitignored — **respaldar aparte** |

> Lo único realmente valioso e **irreemplazable** es la **BD de Postgres**
> (los trámites, fotos y datos que el equipo haya generado) y los **`.env`**
> con los secretos. El código ya está en git.

Qué fluye hacia dónde en el ciclo respaldo → restauración:

```mermaid
flowchart LR
    subgraph origen["Qué respaldar"]
        PG["PostgreSQL<br/>volumen postgres-data"]
        ENV[".env + database/secrets/<br/>gitignored"]
        VOL["Redis<br/>volumen redis-data"]
        GIT["Código y config<br/>→ git origin/main"]
    end
    PG -->|"pg_dump -F c (§1)"| BK["backups/*.dump<br/>+ copia de .env (§2)"]
    ENV --> BK
    VOL -.->|"opcional — solo sesiones"| BK
    GIT -.->|"no hace falta:<br/>ya está en GitHub"| BK
    BK -->|"§3 dump → pg_restore<br/>§4 desastre → seed + restore"| PG2[("PostgreSQL restaurada")]
    BK --> ENV2[".env restaurados"]
```

## 1. Respaldo de la base de datos (pg_dump)

### Opción A — dump SQL (recomendada, portable)

```sh
# Desde el host, contra el Postgres del contenedor
# (el contenedor expone 5432 interno; usar docker compose exec)
cd deploy

# Dump completo de la base 'tpi115'
docker compose exec postgres pg_dump -U tpi115 -d tpi115 -F c -f /tmp/backup_$(date +%Y%m%d_%H%M).dump

# Sacarlo del contenedor al host
docker compose cp postgres:/tmp/backup_*.dump ./backups/
```

> `-F c` = formato custom (comprimido, permite restaurar selectivo).
> El usuario `tpi115` es el migrador/owner — tiene todos los permisos.

### Opción B — solo el esquema + datos (SQL plano)

```sh
docker compose exec postgres pg_dump -U tpi115 -d tpi115 --no-owner --no-privileges > backup_$(date +%Y%m%d).sql
```

### Opción C — respaldo del volumen completo (crudo)

```sh
# Copia el volumen Docker entero (más fiel pero menos portable)
docker run --rm -v deploy_postgres-data:/data -v "${PWD}/backups:/backup" alpine \
  tar czf /backup/pgdata_$(date +%Y%m%d).tar.gz -C /data .
```

## 2. Respaldo de los archivos de configuración/secretos

```sh
# Copiar a una carpeta segura FUERA del repo (están gitignored)
mkdir -p ../respaldos-secrets
cp deploy/env/.env ../respaldos-secrets/env-dotenv.bak
cp deploy/.env ../respaldos-secrets/deploy-dotenv.bak
cp -r database/secrets ../respaldos-secrets/secrets-bak
cp deploy/certs/server.* ../respaldos-secrets/ 2>/dev/null || true
```

> ⚠️ Estos archivos tienen contraseñas y claves — guárdalos donde nadie más
> tenga acceso (no en git, no en Drive público).

## 3. Restaurar la base de datos

### Desde un dump (Opción A)

```sh
# 1. Copiar el dump al contenedor
docker compose cp backups/backup_XXX.dump postgres:/tmp/restore.dump

# 2. Restaurar (reemplaza el contenido de la base)
docker compose exec postgres pg_restore -U tpi115 -d tpi115 --clean --if-exists /tmp/restore.dump

# 3. Reiniciar apps para reconectar
docker compose restart app1 app2 app3
```

### Desde SQL plano (Opción B)

```sh
docker compose cp backups/backup_XXX.sql postgres:/tmp/restore.sql
docker compose exec postgres psql -U tpi115 -d tpi115 -f /tmp/restore.sql
docker compose restart app1 app2 app3
```

### Verificar la restauración

```sh
docker compose exec postgres psql -U tpi115 -d tpi115 -c "SELECT count(*) FROM titulares; SELECT count(*) FROM cuentas;"
curl -k https://10.77.2.10:9443/api/v1/health
```

## 4. Restaurar todo desde cero (desastre total)

Si se pierde el volumen de Postgres completo:

```sh
# 1. Levantar el stack (crea volúmenes vacíos)
cd deploy && docker compose up -d

# 2. Aplicar esquema
docker compose exec postgres psql -U tpi115 -d tpi115 -f /docker-entrypoint-initdb.d/schema_v2.sql 2>/dev/null || \
  docker compose cp ../database/schema/schema_v2.sql postgres:/tmp/schema.sql && \
  docker compose exec postgres psql -U tpi115 -d tpi115 -f /tmp/schema.sql

# 3. Restaurar el dump (si tienes backup)
docker compose cp backups/backup_XXX.dump postgres:/tmp/restore.dump
docker compose exec postgres pg_restore -U tpi115 -d tpi115 --clean --if-exists /tmp/restore.dump

# 4. Si NO hay backup: re-sembrar datos de prueba
cd .. && APP_ENTORNO=PRUEBAS python database/seed/seed_data_v2.py
cd deploy && docker compose restart app1 app2 app3
```

## 5. Buenas prácticas

| Práctica | Por qué |
|---|---|
| **Respaldar antes de cada cambio de esquema** | Un ALTER malo puede corromper datos |
| **Respaldar antes de la defensa** | Si algo se rompe en la demo, restauras el estado conocido |
| **Guardar `.env`/secretos aparte** | Están gitignored — si se pierden, hay que recrear credenciales |
| **Verificar el restore alguna vez** | Un backup no probado no es un backup — restaura en prueba |
| **No usar `down -v`** | Borra los volúmenes = borra toda la BD |
| **Commits frecuentes** | El código ya está en git — eso es tu backup de código |

## 6. Frecuencia sugerida

| Momento | Acción |
|---|---|
| Antes de la defensa | Dump completo + `.env` + certs |
| Antes de un cambio de esquema | Dump completo |
| Diario (automático) | Tarea `TPI115-Respaldo` → `ops.py backup` (proc. 20 §6) |
| Semanal durante desarrollo | Dump (barato, ~MBs) |
| Después de cargar datos importantes | Dump |

## 7. Qué NO se puede recuperar

| Dato | Recuperable | Nota |
|---|---|---|
| Datos de la BD | ✅ con backup | Sin backup → re-seed (datos de prueba) |
| Sesiones de Redis | ⚠️ parcial | Se pierden al reiniciar redis — usuarios re-loguean |
| `stubs_map.json` | ✅ | Se regenera con el seed |
| Código | ✅ | Está en git |
| Secretos `.env` | ⚠️ | Solo si los respaldaste aparte |
| Cert TLS autofirmado | ✅ | Se regenera solo |
| Credenciales VPN | ❌ | Las tiene el docente/admin del hub — no las recuperas tú |
