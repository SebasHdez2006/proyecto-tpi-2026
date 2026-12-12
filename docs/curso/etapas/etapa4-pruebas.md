# Etapa 4 — Desarrollo y reporte de pruebas

> Estado: **En revisión** — cubre lo implementado; la carga completa y la
> prueba inter-grupos formal quedan para la ventana de pruebas VPN.
> La fila de OIDC conserva el estado de esta etapa histórica: actualmente
> el entorno INTERNET usa el IdP Campus y el respaldo INTRANET usa Keycloak
> local; ver `docs/evidencias/internet_e2e_20261209.md`.
> Documentación detallada de cada suite: [`../../tecnico/pruebas.md`](../../tecnico/pruebas.md).
> Convenciones y simbología: `../../convenciones.md`

## 1. Cobertura implementada

Funcionalidades entregadas vs. requisitos (trazabilidad resumida):

| Requisito | Implementación | Estado |
|---|---|---|
| RF-01..04 Registro de titulares y expediente | `POST/GET/PATCH /titulares`, `/mi-expediente` | ✅ |
| RF-05 Foto de expediente | Upload/confirmación presencial, una activa por titular | ✅ |
| RF-06 Carné institucional | Emisión, QR firmado HMAC, renovación, verificación pública | ✅ |
| RF-07 Carta de egresado | Emisión con snapshot, documento imprimible | ✅ |
| RF-08 Citas de atención | Franjas con cupo atómico, comprobante, cancelación | ✅ |
| RF-09 Sesión institucional | OIDC BFF + PKCE (STUB histórico de esta etapa; Campus activo en INTERNET) | ✅ STUB histórico / ✅ Campus verificado |
| RF-10 RBAC por rol | `exigir_staff/admin`, aislamiento por titular (RN-25) | ✅ |
| RF-11 APIs para otros equipos | `/estudiantes/...`, `/carnes/.../vigencia` + `clientes_servicio` | ✅ |
| RNF-01..03 Balanceo 3 nodos | nginx round-robin, stateless + Redis | ✅ |
| RNF-07 Seguridad | Rate limit, cabeceras, cookies HttpOnly/SameSite | ✅ |
| RNF-09 Un código dos despliegues | Todo por `.env`/overrides de compose | ✅ |
| PWA instalable + offline lectura | vite-plugin-pwa, NetworkFirst `/api/*` | ✅ |

Pirámide de pruebas del proyecto (de lo más barato/rápido a lo más lento):

```mermaid
flowchart BT
    L4["Carga k6 — nodes.js<br/>resiliencia y balanceo"]
    L3["UI E2E — *.func.js vía Playwright MCP<br/>13 vistas × roles + axe + contraste.mjs"]
    L2["Smoke E2E — smoke_e2e.sh<br/>API + flujos críticos"]
    L1["Unitarias/integración — tests/unit/*<br/>pytest + psycopg sobre schema_v2.sql"]
    L1 --> L2 --> L3 --> L4
```

## 2. Pruebas unitarias / integración

**Capa de datos** (`tests/unit/`, pytest + psycopg) — ejercitan el DDL
`schema_v2.sql` directamente con rollback por test:

| Suite | Cobertura | Casos negativos (datasets) |
|---|---|---|
| ST-11 | `titulares`: dominios, adscripción, tipo↔carta | tipo inválido, adscripción incoherente |
| ST-12 | `datos_academicos`: 1:1, solo estudiantes | calidad/CUM fuera de CHECK, titular inexistente |
| ST-13 | `franjas_atencion` + `citas_foto` | franja duplicada, cupo excedido, una sola confirmada |
| ST-14 | `fotografias` + `fotografia_archivos` | una activa/titular, checksum, CASCADE |
| ST-15 | `carnes` + `cartas_egresado` | un emitido/titular, código único, snapshot carta |
| ST-16 | `cuentas`, `clientes_servicio`, `bitacora` | roles, sub único, append-only, `app_user` sin DDL |
| ST-17 | Seed y fronteras | titulares/cuentas/franjas/citas/carnes/fotos en escenarios fijos |

```sh
TEST_DATABASE_URL=postgresql://app_user:***@host:5432/tpi115 \
TEST_MIGRADOR_DATABASE_URL=postgresql://tpi115:***@host:5432/tpi115 \
python -m pytest tests/unit -v
```

> No hay `vitest` de frontend ni tests de routers FastAPI todavía — la
> cobertura de API la da el smoke E2E y las pruebas manuales.

## 3. Pruebas de API

- **Smoke E2E** [`tests/e2e/smoke_e2e.sh`](../../../tests/e2e/smoke_e2e.sh):
  flujo completo contra el stack dev — salud, sesión STUB, RBAC, CRUD de
  titular, adscripciones, contacto propio, citas, fotos, carné, carta.
  Cubre casos de error reales: 401 sin auth, 403 rol insuficiente,
  409 duplicado/adscripción inválida, 404 titular ajeno.
- **OpenAPI**: contrato vivo en `/api/docs` (Swagger UI) — autogenerado por
  FastAPI, siempre sincronizado con el código.
- Casos de error del catálogo (`errors.py`): 400/401/403/404/405/409/422/
  429/503 todos con formato único `{error_code, mensaje, detalle,
  request_id, fecha}`.

## 4. Pruebas de balanceo y resiliencia

| Prueba | Cómo | Resultado |
|---|---|---|
| Distribución round-robin | `curl /api/v1/info` repetido | `node_id` rota app1/2/3 (4/4/4 en 12 req) ✅ |
| k6 `nodes.js` | `k6 run -e BASE_URL=… tests/load/nodes.js` | hits por nodo balanceados ✅ |
| Resiliencia a nodo caído | `docker compose stop app2` | nginx `proxy_next_upstream` reintenta en otro nodo ✅ |
| Sesión compartida | login en app1 → request atendido por app3 | Cookie válida (Redis central) ✅ |
| k6 `pnf01_concurrencia.js` | 30 VUs × 5 min, cupo atómico | **Pendiente** — requiere `tokens.json` de las 40 cuentas de carga; ejecutar en ventana VPN |

## 5. Pruebas PWA

- `manifest.webmanifest` + `sw.js` responden 200 tras el build.
- `navigateFallback` sirve `index.html` offline; `denylist /api/` evita
  cachear navegación de API.
- RuntimeCaching `/api/*` NetworkFirst (5 s, 50 entradas, 5 min): lecturas
  recientes disponibles offline; escrituras requieren conexión.
- `autoUpdate` del SW verificado en build.
- Lighthouse formal: **pendiente** (requiere HTTPS válido o flag de
  localhost; con cert autofirmado en VPN el "installable" depende del
  navegador).

## 6. Pruebas del despliegue VPN (inter-grupos)

Despliegue realizado en `HUB_GRUPO2` → `https://10.77.2.100:9443`
(ver [`../../vpn/DESPLIEGUE-VPN.md`](../../vpn/DESPLIEGUE-VPN.md)).

| Prueba | Estado |
|---|---|
| Stack arriba y healthy en la VPN | ✅ |
| Balanceo app1/2/3 desde la IP VPN | ✅ |
| Acceso desde otro equipo del grupo con VPN | Pendiente — cada integrante verifica con su usuario VPN |
| Consumo de la API por otro grupo (prueba formal de la guía) | Pendiente — ventana de pruebas |

## 7. Resultados

| Prueba | Resultado | Evidencia |
|---|---|---|
| pytest ST-11..17 | ✅ verde sobre BD sembrada | `pytest tests/unit -v` |
| Smoke E2E dev | ✅ flujo completo | salida `smoke_e2e.sh` |
| Balanceo `/info` | ✅ rota 4/4/4 | curl repetido |
| Sesión entre nodos | ✅ Redis compartido | cookie válida en app1/2/3 |
| Stack VPN `10.77.2.100:9443` | ✅ accesible | curl -k desde el equipo |
| PWA instalable + offline lectura | ✅ build + SW | manifest/sw.js 200 |
| k6 concurrencia 30 VUs | ⏳ pendiente | requiere tokens.json |
| Prueba inter-grupos formal | ⏳ pendiente | ventana VPN |
