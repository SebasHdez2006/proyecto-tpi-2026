# Inventario de licencias y SBOM (dependencias directas)

> Estado: **En revisión**. Lista de dependencias **directas** del proyecto
> con su licencia. No es un SBOM completo con hashes: para generar uno
> formal usar `pip-licenses` / `npm sbom` / `syft` sobre los lockfiles
> (`backend/requirements.txt`, `frontend/package-lock.json`). Todas las
> licencias son permisivas o de código abierto estándar — **sin copyleft
> restrictivo que obligue a publicar el código**.

## 1. Backend — `backend/requirements.txt` (Python 3.12)

| Paquete | Versión | Licencia |
|---|---|---|
| fastapi | 0.115.6 | MIT |
| uvicorn[standard] | 0.32.1 | BSD-3-Clause |
| pydantic | 2.10.3 | MIT |
| pydantic-settings | 2.7.0 | MIT |
| redis | 5.2.1 | MIT |
| httpx | 0.28.1 | BSD-3-Clause |
| sqlalchemy | 2.0.36 | MIT |
| alembic | 1.14.0 | MIT |
| psycopg[binary] | 3.2.3 | LGPL-3.0 (driver, uso por enlace dinámico — sin obligación de abrir código propio) |
| python-multipart | 0.0.20 | Apache-2.0 |
| PyJWT[crypto] | 2.10.1 | MIT |
| argon2-cffi | 23.1.0 | MIT |
| Pillow | 11.0.0 | MIT-CMU |

`monitor/requirements.txt` usa un subconjunto de los anteriores
(fastapi, uvicorn, psycopg, redis, httpx, pydantic — mismas versiones).

## 2. Frontend — `frontend/package.json` (Node 22)

| Paquete | Versión | Licencia |
|---|---|---|
| react / react-dom | 18.3.1 | MIT |
| bootstrap | 5.3.3 | MIT |
| qrcode | ^1.5.4 | MIT |
| vite | 5.4.11 | MIT |
| @vitejs/plugin-react | 4.3.4 | MIT |
| vite-plugin-pwa | 0.21.1 | MIT (incluye Workbox, Apache-2.0) |
| vitest | 2.1.9 | MIT |

## 3. Imágenes base Docker

| Imagen | Licencia |
|---|---|
| `python:3.12-slim` | PSF-2.0 (Python) |
| `node:22-alpine` | MIT (Node.js) |
| `nginx:alpine` | BSD-2-Clause |
| `postgres:16-alpine` | PostgreSQL License |
| `redis:7-alpine` | RSALv2/SSPLv1 (Redis 7 — source-available, uso interno permitido) |
| `quay.io/keycloak/keycloak:26.0.7` | Apache-2.0 |

## 4. Herramientas de prueba y operación (no se despliegan)

| Herramienta | Licencia |
|---|---|
| pytest / httpx (tests) | MIT / BSD-3 |
| k6 (`tests/load/`) | AGPL-3.0 (solo uso local de pruebas, no se distribuye) |
| Playwright (`tests/ui/`) | Apache-2.0 |
| SoftEther VPN Client | GPLv2 (software del fabricante, no nuestro) |

## 5. Notas

- **Redis 7** usa RSALv2/SSPLv1 (source-available): usarlo como servicio
  interno en contenedores no restringe el proyecto; no se redistribuye.
- **psycopg** es LGPL-3.0: se usa como librería enlazada sin
  modificaciones — no obliga a abrir el código del proyecto.
- **Dependencias transitivas**: el detalle completo vive en
  `frontend/package-lock.json` y en el árbol de `pip`; si se requiere
  auditoría formal de licencias de transitivas, generarlo con
  `pip-licenses --format=csv` / `npx license-checker`.
- Al agregar una dependencia: preferir versiones publicadas hace >7 días
  y licencia permisiva (MIT/Apache/BSD); registrar aquí si es una
  dependencia directa nueva.
