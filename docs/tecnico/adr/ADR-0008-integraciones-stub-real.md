# ADR-0008 — Integraciones externas en modo STUB/REAL con `stubs_map.json`

**Estado**: Aceptado · **Fecha**: etapa de diseño · **Implementado**: sí

## Contexto

El sistema consume APIs de Colecturía, Biblioteca, Catálogos e
Identidad, y ofrece APIs a Colecturía, Proceso de Grado y Biblioteca.
Esos sistemas **no están disponibles** durante el desarrollo ni en la
defensa; la guía exige APIs propias programadas a mano y HTTPS siempre.

## Decisión

`INTEGRACION_MODO` conmuta el comportamiento en `backend/app/services/
externals.py`:

- **STUB**: respuestas deterministas desde
  `database/stubs/stubs_map.json` (escenarios por `identificador`:
  solvencias, multas, catálogos). El archivo se **monta en vivo** en los
  contenedores → se regeneran escenarios con el seed sin rebuild.
- **REAL**: `httpx` con timeout (`INTEGRACION_TIMEOUT_MS=5000`),
  reintentos **solo en GET**, `verify` TLS según `APP_ENV_MODE`, tokens
  `*_API_TOKEN` por servicio.
- **PRODUCCION**: el STUB queda desactivado — sin integraciones reales
  configuradas, el sistema responde 503 en vez de fingir.
- Las APIs **ofrecidas** (`ofrecidas.py`) exigen `Authorization: Bearer
  svc_...` validado con Argon2id contra `clientes_servicio`.

## Alternativas consideradas

| Alternativa | Por qué se descartó |
|---|---|
| Mockear en cada router | Duplica lógica; el punto único `externals.py` mantiene el contrato |
| Esperar a los sistemas reales para desarrollar | Bloquea todo el proyecto; el stub es determinista y versionado |
| WireMock/MockServer externo | Infraestructura extra que no forma parte del entregable |
| Borrar los stubs en producción a nivel de código | `APP_ENTORNO` ya lo garantiza por configuración (ADR-0006) |

## Consecuencias

- **Positivas**: desarrollo y pruebas 100 % offline; escenarios de error
  (insolvencia, multas) reproducibles; el contrato de integración queda
  documentado en `integraciones.md` §2-3.
- **Negativas**: los stubs pueden divergir de los sistemas reales →
  `stubs_map.json` debe actualizarse cuando el docente entregue
  credenciales/endpoints (procedimiento 01 y checklist 13).
- **Referencias**: [integraciones.md](../integraciones.md),
  `database/stubs/stubs_map.json`, [06-secuencias.md](../../diagrams/06-secuencias.md).
