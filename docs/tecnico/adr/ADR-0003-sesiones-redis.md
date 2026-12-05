# ADR-0003 — Sesiones centralizadas en Redis (sin sticky sessions)

**Estado**: Aceptado · **Fecha**: etapa de diseño · **Implementado**: sí

## Contexto

La guía exige **3 nodos de aplicación** tras un balanceador y prohíbe
sticky sessions. La sesión debe poder revocarse de inmediato al cerrar
sesión, en cualquier nodo.

## Decisión

Sesión **opaca en cookie** `carne_sesion` (`sid.f`, `HttpOnly`,
`SameSite=Strict`, `Secure` solo en INTERNET) con los datos reales
(`sub`, `rol`, `jti`) en **Redis** (`sesion:<sid>`, TTL 8 h). Los `jti`
revocados se guardan aparte → revocación inmediata sin réplica que
esperar. Rate limiting por IP también en Redis (ventana fija,
fail-open). Persistencia AOF en el contenedor.

## Alternativas consideradas

| Alternativa | Por qué se descartó |
|---|---|
| JWT stateless por request | Sin estado central → revocación difícil; la guía pide sesión que se pueda cerrar al instante |
| Sticky sessions (ip_hash/cookie) | **Prohibidas por la guía**; además ocultan fallos de nodo |
| Sesiones en PostgreSQL | Más lento por request; Redis es el store natural para TTLs y contadores |
| Memoria por nodo | Rompe el requisito multi-nodo |

## Consecuencias

- **Positivas**: cualquier nodo atiende cualquier request (round-robin
  puro); logout con efecto inmediato en todo el clúster; rate-limit
  consistente entre nodos.
- **Negativas**: **Redis es punto único de fallo** — si cae, las sesiones
  se pierden (los usuarios reingresan; rate-limit pasa a fail-open).
  Mejora opcional documentada: Redis Sentinel/réplica.
- **Referencias**: `backend/app/services/session_store.py`,
  [seguridad.md](../seguridad.md) §4-5, [06-secuencias.md](../../diagrams/06-secuencias.md).
