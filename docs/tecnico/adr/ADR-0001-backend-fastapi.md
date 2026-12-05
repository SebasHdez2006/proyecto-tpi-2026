# ADR-0001 — Backend con Python + FastAPI + Uvicorn

**Estado**: Aceptado · **Fecha**: etapa de diseño (Fase 0) · **Implementado**: sí

## Contexto

El sistema expone una API REST `/api/v1` con autenticación OIDC, roles,
trámites transaccionales (carnés, cartas, citas con cupo) e integraciones
con sistemas externos. La guía del curso exige APIs programadas a mano
(prohibidos json-server, Supabase, Firebase, PostgREST, Hasura).

## Decisión

Backend en **Python 3.12 + FastAPI**, servido por **Uvicorn** (ASGI),
validación de datos con **Pydantic v2** (`pydantic-settings` para la
configuración por variables de entorno) y documentación OpenAPI
autogenerada en `/api/docs`.

## Alternativas consideradas

| Alternativa | Por qué se descartó |
|---|---|
| Django / Flask | Más o menos ASíncrono; la guía prioriza APIs REST ligeras con OpenAPI automático |
| Node.js (Express/Nest) | El equipo tenía más experiencia en Python; se buscaba curva corta |
| Hasura/PostgREST/low-code | **Prohibidos por la guía** — las APIs deben programarse |

## Consecuencias

- **Positivas**: OpenAPI gratis en `/api/docs`; tipado y validación con
  Pydantic; `async`/`await` para las llamadas a sistemas externos;
  ecosistema maduro de ORM (SQLAlchemy) y migraciones (Alembic).
- **Negativas**: menor paralelismo bruto que Go/Node para CPU-bound
  (irrelevante al volumen del proyecto); deploy requiere imagen Python
  (~150 MB) en vez de binario estático.
- **Referencias**: `backend/`, `backend/app/core/config.py`,
  [seleccion-tecnologica.md](../../curso/fase0/seleccion-tecnologica.md).
