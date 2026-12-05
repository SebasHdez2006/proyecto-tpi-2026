# legacy/ — Elementos obsoletos de la PoC (Fase 0)

Material conservado con fines históricos que **ya no usa el sistema Etapa 2**.
No forma parte del código activo; puede eliminarse cuando se confirme que la
Etapa 2 está cerrada.

| Ruta | Qué era | Por qué es obsoleto |
|---|---|---|
| `backend/app/models/item.py` | Modelo SQLAlchemy `Item` (tabla `items`) | La Fase 0 usaba una tabla genérica; Etapa 2 usa las 11 tablas de `database/schema/schema_v2.sql` (`app/models/domain.py`). |
| `backend/app/core/security.py` | `require_service_key` con header `X-Service-Key` | Reemplazado por `app/core/deps.py`: servicios se autentican con `Authorization: Bearer` + hash Argon2id en `clientes_servicio`. |
| `backend/app/api/v1/routers/session.py` | Router PoC `/session`, `/session/login`, `/session/logout` con contador en Redis | Reemplazado por `app/api/v1/routers/sesion.py` (INT-09: canje OIDC `{code, code_verifier}`, cookies HttpOnly, `sesion:{sid}`/`revocado:{jti}`). Ya no está incluido en `api/v1/router.py`. |
| `backend/alembic/versions/0001_initial.py` | Migración que creaba la tabla `items` | La base canónica es `database/schema/schema_v2.sql`. Pendiente: regenerar la migración baseline de las 11 tablas con `alembic revision --autogenerate` dentro del contenedor app. |
| `frontend/src/syncQueue.js` | Cola offline IndexedDB | El contrato §3.5.4 clasifica las operaciones como NetworkOnly: sin cola offline ni datos locales. |
| `frontend/src/hooks.js` | `useOnline`, `useInstallPrompt` del demo PoC | La `App.jsx` actual no los importa. |
| `database/schema.sql` | DDL v1 de la PoC | Sustituido por `database/schema/schema_v2.sql` (sección 4.3 del documento de diseño). |
| `database/seed_data.py` | Seed v1 de la PoC | Sustituido por `database/seed/seed_data_v2.py` (volumetría realista, credenciales Argon2id sin secretos en claro). |

## Notas

- `tests/load/nodes.js` (k6) se conserva en `tests/load/` porque sigue siendo
  útil para verificar el balanceo least_conn entre app1/app2/app3 (AGENTS.md).
- `backend/app/api/v1/routers/health.py` e `info.py` se conservan: `/api/v1/info`
  expone `node_id` para la verificación de rotación de nodos.
- Las suites `tests/unit/test_st11..17_*.py` ejercitan `schema_v2.sql` +
  `seed_data_v2.py` directamente contra PostgreSQL (no el backend HTTP).
