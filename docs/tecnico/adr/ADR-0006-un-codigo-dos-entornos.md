# ADR-0006 — Un solo código para internet/intranet vía `.env` + overrides

**Estado**: Aceptado · **Fecha**: requisito de la guía · **Implementado**: sí

## Contexto

La guía exige **un solo código fuente** que opere en internet e intranet;
toda diferencia debe vivir en configuración (`.env`) y overrides de
compose, nunca en bifurcaciones del código.

## Decisión

Toda la variabilidad va por **variables de entorno** (`backend/app/core/
config.py` con pydantic-settings) y **archivos compose por entorno**:

| Variable / archivo | Efecto |
|---|---|
| `APP_ENV_MODE` = `INTRANET`/`INTERNET` | Cookies `Secure`, verificación TLS saliente a IdP/APIs |
| `APP_ENTORNO` = `DESARROLLO`/`PRUEBAS`/`PRODUCCION` | En prod el STUB se desactiva |
| `INTEGRACION_MODO` = `STUB`/`REAL` | APIs externas simuladas o reales |
| `AUTH_*`, `IDENTIDAD_API_URL` | Issuer, JWKS, client_id/secret, redirect del IdP |
| `env/.env.intranet` / `env/.env.internet` | Plantillas completas por entorno (versionadas, sin secretos) |
| `docker-compose.intranet.yml` / `.internet.yml` | Overrides: dominio, perfil `idp` (Keycloak) |
| `deploy/.env` (raíz compose) | Puertos publicados y args de build del frontend |

El launcher (`launcher/app.py`) automatiza este cambio de modo.

## Alternativas consideradas

| Alternativa | Por qué se descartó |
|---|---|
| Dos ramas / dos repos | **Prohibido por la guía**; duplica mantenimiento |
| Feature flags en código | La guía pide configuración, no `if entorno:` repartidos |
| Imágenes distintas por entorno | Mismo binario con distinta config es más auditable |

## Consecuencias

- **Positivas**: un `git clone` levanta cualquier entorno; el cambio
  intranet↔internet es copiar un `.env` + un override; el STUB permite
  desarrollar/probar sin depender de sistemas externos.
- **Negativas**: la configuración es un **punto de fallo silencioso** —
  un `.env` mal copiado cambia el comportamiento sin error de compilación
  (mitigado con validación pydantic al arranque y checklist del
  procedimiento 05).
- **Referencias**: catálogo completo en
  [variables-entorno.md](../variables-entorno.md), [04-despliegue.md](../../diagrams/04-despliegue.md).
