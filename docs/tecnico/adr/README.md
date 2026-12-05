# Registros de Decisiones de Arquitectura (ADR)

> Estado: **En revisión**. Cada ADR documenta una decisión técnica
> **ya tomada e implementada**: contexto, decisión, alternativas
> descartadas y consecuencias. Las decisiones narradas de forma continua
> están en [`../arquitectura.md`](../arquitectura.md) §8; aquí se formalizan
> como registros inmutables (si una decisión cambia, se crea un ADR nuevo
> que la reemplaza — no se edita el histórico).

Formato de cada ADR: **Estado · Contexto · Decisión · Alternativas ·
Consecuencias**.

## Índice

| ADR | Decisión | Estado |
|---|---|---|
| [ADR-0001](ADR-0001-backend-fastapi.md) | Backend con Python + FastAPI + Uvicorn | Aceptado |
| [ADR-0002](ADR-0002-frontend-react-pwa.md) | Frontend React 18 + Vite + PWA | Aceptado |
| [ADR-0003](ADR-0003-sesiones-redis.md) | Sesiones centralizadas en Redis, sin sticky sessions | Aceptado |
| [ADR-0004](ADR-0004-postgres-sqlalchemy-alembic.md) | PostgreSQL + SQLAlchemy + Alembic | Aceptado |
| [ADR-0005](ADR-0005-nginx-frontal-unico.md) | Nginx como único punto de entrada (TLS + estáticos + balanceo) | Aceptado |
| [ADR-0006](ADR-0006-un-codigo-dos-entornos.md) | Un solo código para internet/intranet vía `.env` + overrides | Aceptado |
| [ADR-0007](ADR-0007-oidc-bff.md) | OIDC con patrón BFF (el backend custodia los tokens) | Aceptado |
| [ADR-0008](ADR-0008-integraciones-stub-real.md) | Integraciones externas en modo STUB/REAL con `stubs_map.json` | Aceptado |
