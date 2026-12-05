# Procedimiento 11 — Actualizar imágenes Docker y redesplegar

> Caso: hay que **reconstruir imágenes**, desplegar solo una parte del
> sistema, limpiar imágenes viejas o volver atrás **sin recompilar**.
> Para el ciclo completo código → servidor (commit, pull, verificación,
> rollback por git) ver [`10-actualizacion.md`](10-actualizacion.md); este
> manual es la parte de **imágenes Docker**.
>
> Regla de oro: el servidor corre **imágenes construidas desde `main`** —
> los datos persisten en volúmenes, un rebuild no los toca.

## 0. Las imágenes del sistema

```sh
docker images
```

| Imagen | Tamaño aprox. | Contiene | Se reconstruye cuando… |
|---|---|---|---|
| `deploy-nginx:latest` | ~104 MB | nginx + **frontend ya compilado** (`dist/`) + entrypoint TLS | Cambia `frontend/`, `deploy/nginx/` o `index.html` |
| `deploy-app1:latest` | ~339 MB | Backend FastAPI (Python + deps + código) | Cambia `backend/` o `requirements.txt` |
| `deploy-app2:latest` | ~339 MB | **Idéntica a app1** (mismo Dockerfile, otro tag) | Igual que app1 |
| `deploy-app3:latest` | ~339 MB | **Idéntica a app1** | Igual que app1 |
| `postgres:16-alpine` | ~419 MB | Imagen base — **no se construye**, se descarga | Casi nunca (pin de versión en compose) |
| `redis:7-alpine` | ~57 MB | Imagen base — no se construye | Casi nunca |
| `<none>` / `dangling` | variable | Residuos de builds anteriores | Limpieza periódica (§5) |

> Las 3 imágenes `deploy-app*` tienen **el mismo contenido** (mismo
> Dockerfile `backend/`); compose las construye por separado pero la caché
> de capas hace que la 2ª y 3ª sean rápidas. nginx es multi-stage: dentro
> de la imagen corre `npm ci` + `vite build`, por eso es la parte lenta.

Mapa imagen → contenedor → tráfico:

```mermaid
flowchart LR
    subgraph build["Imágenes construidas (compose build)"]
        NGX["deploy-nginx:latest<br/>nginx + frontend dist + TLS"]
        APPIMG["deploy-app1/2/3:latest<br/>mismo Dockerfile, mismo contenido"]
    end
    subgraph base["Imágenes base (pull, no se construyen)"]
        PG["postgres:16-alpine"]
        RD["redis:7-alpine"]
    end
    subgraph contenedores["Contenedores en ejecución"]
        C1["nginx<br/>:9443 TLS · :8080 redirect"]
        C2["app1 · app2 · app3<br/>:8000 interno"]
        C3["postgres :5432"]
        C4["redis :6379"]
    end
    NGX --> C1
    APPIMG --> C2
    PG --> C3
    RD --> C4
    C1 -->|"round-robin /api"| C2
    C2 --> C3
    C2 --> C4
```

## 1. Reconstruir solo lo que cambió

`docker compose build` **solo construye la imagen — NO recrea el
contenedor**. Desplegar exige el `up -d` después.

```sh
cd deploy

# Solo FRONTEND (lo más común: textos, vistas, estilos)
docker compose build nginx
docker compose up -d nginx          # recrea solo nginx (~10 s)

# Solo BACKEND (endpoints, lógica, requirements)
docker compose build app1 app2 app3
docker compose up -d app1 app2 app3

# TODO el stack (frontend + backend) — el caso general
docker compose up -d --build

# Build limpio sin caché (cuando un cambio "no se ve" o deps raras)
docker compose build --no-cache nginx

# Traer bases actualizadas antes de construir (--pull)
docker compose build --pull nginx
```

> ⏱️ Tiempos orientativos en este equipo: backend ~30-60 s (cache caliente),
> frontend ~1-3 min (npm ci + vite dentro del build). Durante el recreate
> hay segundos de indisponibilidad — evita en plena prueba.

## 2. Desplegar sin reconstruir imagen

```sh
cd deploy

docker compose up -d                 # recrea contenedores si imagen/config cambió
docker compose restart app2          # reinicia un nodo (prueba de resiliencia)
docker compose up -d --force-recreate nginx   # recrea aunque nada haya cambiado
```

Útil cuando el cambio fue solo de **configuración**: `deploy/.env`
(puertos/DOMAIN), `deploy/env/.env` (variables de la app), `nginx.conf`,
certificados en `deploy/certs/`.

## 3. Etiquetar la imagen actual antes de actualizar (rollback rápido)

Antes de un `--build` importante, guarda la imagen que está corriendo:

```sh
cd deploy
docker tag deploy-nginx:latest deploy-nginx:prev-20260205
docker tag deploy-app1:latest deploy-app1:prev-20260205
docker tag deploy-app2:latest deploy-app2:prev-20260205
docker tag deploy-app3:latest deploy-app3:prev-20260205

# ... hacer el update normal (proc.10) ...
# Si sale bien, las :prev se pueden borrar en la limpieza (§5).
```

**Rollback instantáneo** (sin recompilar, ~10 s):

```sh
docker tag deploy-nginx:prev-20260205 deploy-nginx:latest
docker tag deploy-app1:prev-20260205 deploy-app1:latest
# (repetir app2/app3 si el cambio fue de backend)
docker compose up -d                # recrea con la imagen anterior
```

> Alternativa sin tags: `git revert` + rebuild (proc.10 §8) — más lento
> (~2-3 min de build) pero deja el historial limpio.

## 4. Cuándo NO hace falta tocar imágenes

| Cambio | Acción correcta |
|---|---|
| `deploy/env/.env` (variables de la app) | `docker compose restart app1 app2 app3` |
| `deploy/.env` (puertos/DOMAIN) o `nginx.conf` | `docker compose up -d` (recrea nginx) |
| `deploy/certs/` (certificados TLS) | `docker compose restart nginx` |
| `database/stubs/stubs_map.json` | **Nada** — volumen montado, se recarga solo |
| Esquema de BD (`schema_v2.sql`) | `psql` manual — la imagen no cambia |
| Datos de prueba (seed) | Re-ejecutar seed + `restart` de apps |
| Código en `frontend/` o `backend/` | **Rebuild** (§1) — esto sí toca imágenes |

## 5. Limpieza de imágenes

Cada `--build` deja la imagen anterior como `dangling` (`<none>`).

```sh
# Ver cuánto espacio ocupan las imágenes y el caché de build
docker system df

# Borrar SOLO imágenes colgantes (<none>) — seguro, recomendado tras updates
docker image prune -f

# Borrar caché de build (suele ser lo más grande)
docker builder prune -f

# Ver imágenes sin contenedor que las use
docker images -f "dangling=true"
```

> ⚠️ **NO uses `docker image prune -a` a la ligera**: borra *toda* imagen
> que ningún contenedor use — en este equipo también viven otros
> proyectos (`sfe_*`, `colibri`) y perderías sus imágenes, obligando a
> re-descargarlas. Para borrar una imagen puntual:
> `docker rmi deploy-nginx:prev-20260205`.

## 6. Verificación post-despliegue

```sh
# Estado: todo running/healthy
docker compose -f deploy/docker-compose.yml ps

# Balanceo: debe rotar app1/app2/app3
curl -k https://10.77.2.100:9443/api/v1/info

# Salud
curl -k https://10.77.2.100:9443/api/v1/health

# El frontend nuevo se está sirviendo:
# el hash del asset en index.html debe coincidir con dist/ local
curl -k https://10.77.2.100:9443/ | grep -o 'index-[^"]*\.js'
ls frontend/dist/assets/index-*.js
```

## 7. Problemas comunes

| Síntoma | Causa | Solución |
|---|---|---|
| `up -d --build` tarda mucho | Caché fría o `--no-cache` | Normal la 1ª vez; builds siguientes usan caché |
| El cambio "no aparece" tras build | Se hizo `build` sin `up -d`, o caché envenenada | `up -d <svc>`; si persiste `build --no-cache` |
| 502 Bad Gateway tras recreate | Los `app*` aún arrancan (~20-30 s) | Esperar y reintentar `/health` |
| Disco lleno | Imágenes `<none>` + caché de build acumulados | `docker image prune -f` + `docker builder prune -f` |
| Quiero volver sin recompilar | — | Tag `:prev` antes del update (§3) |
