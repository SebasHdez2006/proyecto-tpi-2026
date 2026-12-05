# Procedimiento 10 — Actualización del sistema desplegado

> Caso: hay cambios nuevos (tuyos o de un compañero) y hay que llevarlos al
> servidor VPN que está corriendo. Este manual cubre el ciclo completo:
> commit → push → pull en el servidor → rebuild → verificación → rollback.

## 0. El modelo

```mermaid
flowchart LR
    DEV["Tu máquina (dev)<br/>git commit + push"] --> GH["GitHub<br/>origin/main"]
    GH -->|"git pull"| SRV["Servidor VPN 10.77.2.100<br/>git pull + compose up -d --build"]
    SRV --> VOL[("volúmenes Postgres/Redis<br/>persisten — rebuild no los toca")]
    SRV -.->|"rollback: git revert<br/>+ compose up -d --build (§5)"| GH
```

- **El servidor corre lo que está en `main`** — no corre tu working copy.
- Los datos (Postgres/Redis) **persisten** en volúmenes — un rebuild no
  los toca.
- `stubs_map.json` se actualiza **sin rebuild** (volumen montado).

## 1. Antes de actualizar — respaldar

```sh
# Dump de la BD por si el cambio rompe algo (ver proc.09)
cd deploy
docker compose exec postgres pg_dump -U tpi115 -d tpi115 -F c -f /tmp/pre_update.dump
docker compose cp postgres:/tmp/pre_update.dump ./backups/pre_update_$(date +%Y%m%d).dump 2>/dev/null || mkdir -p backups
```

> Si el cambio es solo frontend o solo `.env`, el respaldo es opcional.
> Si toca esquema o lógica de trámites, **sí respalda**.

## 2. Traer los cambios al servidor

En el equipo servidor (el que corre Docker):

```sh
cd "D:\Backup_Sebas\UES\Ciclo 6\TPI115\Proyecto_TPI115_2026"
git pull origin main
```

> Si el servidor es **el mismo equipo** donde desarrollas (tu caso actual:
> el coordinador corre todo en su PC), el "servidor" y "dev" son el mismo —
> solo haz `git pull` si trabajaste en otra máquina, o ya estás en el código
> actual.

## 3. Reconstruir y levantar

```sh
cd deploy
docker compose up -d --build
```

> Para rebuild **selectivo** (solo frontend o solo backend), tags de
> rollback a nivel imagen y limpieza de `<none>` ver
> [`11-imagenes-docker.md`](11-imagenes-docker.md).

Esto:
- Reconstruye las imágenes que cambiaron (nginx si tocó frontend,
  app1/2/3 si tocó backend, postgres/redis solo si cambió su imagen).
- Recrea los contenedores con la nueva imagen.
- **NO borra** los volúmenes de datos.

> ⏱️ Tarda ~1-3 min (el build del frontend dentro de nginx es lo lento).
> Durante el rebuild hay segundos de indisponibilidad — evita hacerlo en
> plena prueba de la VPN.

## 4. Verificar que quedó bien

```sh
# Estado
docker compose -f deploy/docker-compose.yml ps          # todo running/healthy

# Balanceo
curl -k https://10.77.2.100:9443/api/v1/info            # rota app1/2/3

# Salud
curl -k https://10.77.2.100:9443/api/v1/health          # {"status":"ok"}

# El cambio específico
curl -k https://10.77.2.100:9443/api/v1/<lo-que-cambiaste>

# En el navegador
https://10.77.2.100:9443                                  # la app + el cambio
```

## 5. Casos según qué cambió

| Cambio | ¿Rebuild? | Comando extra |
|---|---|---|
| Solo frontend (`App.jsx`, `styles.css`) | Sí (imagen nginx) | `up -d --build` |
| Solo backend (`backend/app/`) | Sí (app1/2/3) | `up -d --build` |
| Solo `.env` (`deploy/env/.env`) | No (restart) | `docker compose restart app1 app2 app3` |
| Solo `stubs_map.json` | **No** | nada — se recarga por mtime |
| Esquema BD (`schema_v2.sql`) | No | aplicar el SQL manual (§6) |
| Datos de prueba (`seed_data_v2.py`) | No | re-ejecutar seed (destructivo) |
| `deploy/.env` (puertos/DOMAIN) | No | `docker compose up -d` (recrea nginx) |
| `nginx.conf` | Sí | `up -d --build` |

## 6. Si el cambio toca el ESQUEMA de la BD

El esquema no se migra solo — hay que aplicarlo:

```sh
# Aplicar schema_v2.sql como migrador (idempotente)
docker compose exec postgres psql -U tpi115 -d tpi115 -f /tmp/schema.sql
# (primero copiar el archivo: docker compose cp ../database/schema/schema_v2.sql postgres:/tmp/schema.sql)
```

> Para cambios destructivos (ALTER de columna con datos), hacer el ALTER
> manual y luego actualizar `schema_v2.sql` para que una instalación nueva
> quede igual. **Respaldar antes** (paso 1).

## 7. Si el cambio toca los DATOS de prueba

```sh
# Re-sembrar (TRUNCATE — destructivo, solo PRUEBAS/DESARROLLO)
cd ..
APP_ENTORNO=PRUEBAS python database/seed/seed_data_v2.py
cd deploy && docker compose restart app1 app2 app3
```

> Pierde los trámites/citas creados en la sesión. Para agregar datos sin
> borrar, insertar a mano con SQL.

## 8. Rollback — algo salió mal

### Opción A — revertir el último commit

```sh
git log --oneline -5                  # encontrar el commit malo
git revert <hash>                     # o git reset --hard HEAD~1 si no se pusheó
git push origin main
cd deploy && docker compose up -d --build   # reconstruir la versión anterior
```

### Opción B — restaurar la BD

Si el cambio corrompió datos:
```sh
docker compose cp backups/pre_update_XXX.dump postgres:/tmp/restore.dump
docker compose exec postgres pg_restore -U tpi115 -d tpi115 --clean --if-exists /tmp/restore.dump
docker compose restart app1 app2 app3
```

### Opción B2 — solo un contenedor

```sh
docker compose stop app2              # tumbar el nodo problemático
docker compose up -d --build app2     # reconstruir solo ese
# nginx sigue balanceando a app1/app3 mientras tanto
```

## 9. Actualización desde otro equipo del grupo

Si un compañero hizo cambios y los pusheó:

```sh
# En TU máquina (dev)
git pull origin main
# Revisar qué cambió
git log --oneline -5
git diff HEAD~1 --stat

# Si estás en el servidor, desplegar:
cd deploy && docker compose up -d --build
```

> Regla del equipo: **antes de desplegar cambios de otro, revísalos**
> (`git diff`) y corre las verificaciones del §4. Si toca esquema o datos,
> coordinar porque puede afectar a todos.

## 10. Checklist de actualización

- [ ] `git pull origin main` — traer lo último
- [ ] Revisar qué cambió (`git log`, `git diff`)
- [ ] Respaldo de BD si el cambio es de datos/esquema (proc.09)
- [ ] `docker compose up -d --build`
- [ ] `docker compose ps` → todo healthy
- [ ] `/api/v1/info` rota nodos, `/health` ok
- [ ] Verificar el cambio específico en el navegador
- [ ] Si hay esquema nuevo → aplicar `schema_v2.sql`
- [ ] Si hay datos nuevos → re-seed (destructivo) o insert manual
- [ ] Actualizar `docs/` si el cambio lo amerita

## 11. Frecuencia sugerida

- **Durante desarrollo activo**: actualiza cuando haya una funcionalidad
  estable — no cada commit pequeño.
- **Antes de la defensa**: congela el código (`main` estable), un último
  `pull`+`build`, y NO más cambios hasta después de la presentación.
- **Después de la defensa**: retomar iteración normal.
