# ADR-0004 — PostgreSQL 16 + SQLAlchemy + Alembic

**Estado**: Aceptado · **Fecha**: etapa de diseño · **Implementado**: sí

## Contexto

El dominio tiene 11 tablas con relaciones, restricciones de negocio
(CHECKs, unicidad parcial, triggers append-only) y transacciones
críticas: emisión de trámites con idempotencia, cupo de citas,
sustitución de carnés. Se requiere un motor relacional ACID.

> **Evolución del esquema:** este ADR se conserva como registro de la
> decisión original. El esquema implementado tiene 12 tablas: la migración
> `0002_consumo_api` agregó la tabla `consumo_api` después del baseline.

## Decisión

**PostgreSQL 16** (imagen `postgres:16-alpine`) como único almacén de
datos, acceso con **SQLAlchemy 2.0** (modelos en
`backend/app/models/domain.py`) y migraciones versionadas con
**Alembic** (`backend/alembic/`). El DDL canónico sigue siendo
`database/schema/schema_v2.sql`: la revisión baseline
`0001_esquema_v2` lo ejecuta literal y las siguientes evolucionan el
esquema.

## Alternativas consideradas

| Alternativa | Por qué se descartó |
|---|---|
| MySQL / MariaDB | Menos expresivo para CHECKs, triggers y `GENERATED ALWAYS AS IDENTITY`; Postgres es el estándar de la asignatura |
| SQLite | Sin concurrencia multi-nodo ni tipos ricos (`INET`, `JSONB`) |
| MongoDB / NoSQL | El dominio es relacional con integridad fuerte (cupo, un solo carné emitido) |
| SQLite/PostgREST | APIs prohibidas por la guía |

## Consecuencias

- **Positivas**: ACID real para trámites; restricciones de negocio
  declaradas en DDL (defensa en profundidad bajo la app); una sola
  imagen `alpine` liviana; `alembic upgrade head` reproduce el esquema.
- **Negativas**: Postgres es **punto único de fallo** (aceptado en
  alcance); el DDL usa features que Alembic no expresa solo (triggers,
  CHECKs compuestos) → el baseline incrusta el SQL literal, lo que exige
  disciplina al evolucionar.
- **Referencias**: [base-de-datos.md](../base-de-datos.md), [README.md](../../../README.md) §Migraciones.
