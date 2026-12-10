# Contribuir al proyecto

Guía breve para incorporar cambios al Sistema de Registro de Personas.
Para el alta completa de un compañero nuevo ver
[`docs/procedimientos/08-nuevo-integrante.md`](docs/procedimientos/08-nuevo-integrante.md)
y para montar el entorno desde un clone limpio
[`docs/procedimientos/15-devops-entorno-desarrollo.md`](docs/procedimientos/15-devops-entorno-desarrollo.md).

## 1. Reglas de oro

1. **Un solo código para internet e intranet** — toda diferencia va en
   `.env` / overrides de compose (ADR-0006). Nada de `if entorno:` en el
   código.
2. **APIs REST programadas a mano** — prohibidos json-server, Supabase,
   Firebase, PostgREST, Hasura (regla del curso).
3. **Sin sticky sessions** — el estado compartido vive en Redis/Postgres.
4. **HTTPS siempre** — el frontal nginx termina TLS.
5. **Secretos nunca al repo** — `.env`, `secrets/`, `database/secrets/`
   están gitignored; las plantillas (`env/.env.*`) no llevan valores
   reales.
6. **Commits con tu identidad** — el `git config` local ya define autor y
   committer; no añadir trailers de bots ni co-autorías automáticas
   (regla del equipo).

## 2. Antes de commitear

```sh
# Backend: suites de datos + humo
cd backend && pytest ../tests/unit -v
../deploy/... smoke_e2e.sh   # ver docs/pruebas/devs-pruebas.md §2

# Frontend: build + tests
cd frontend && npm run build && npm test

# Si tocaste la UI: contraste/axe (docs/pruebas/devs-pruebas.md §4)
```

Checklist completo pre-push: [devs-pruebas.md](docs/pruebas/devs-pruebas.md) §5.

## 3. Convenciones
- **Finales de línea**: los scripts Bash (`*.sh`) deben conservar LF,
  incluso en Windows. La configuración de `.gitattributes` garantiza
  esta normalización y evita errores de ejecución dentro de contenedores Linux.
- **Documentación**: español técnico, Markdown, convenciones en
  [`docs/convenciones.md`](docs/convenciones.md). Si cambias el sistema,
  actualiza el doc correspondiente **en el mismo commit**.
- **Commits**: estilo observado en el repo (`feat:`, `fix:`, `docs:`,
  `chore:`, `refactor:`, `test:`, `security:`) con descripción breve del
  porqué.
- **Ramas**: trabajo directo o ramas cortas por feature; integración por
  merge/pull — ver `docs/procedimientos/14-devops-git.md`.
- **Migraciones**: cambios de esquema → nueva revisión Alembic + DDL
  canónico `database/schema/schema_v2.sql` actualizado (fuente de
  verdad).
- **Variables de entorno nuevas**: registrarlas en
  [`docs/tecnico/variables-entorno.md`](docs/tecnico/variables-entorno.md)
  y en las plantillas `deploy/env/.env.intranet` / `.env.internet`.
- **Diagramas**: si cambia la arquitectura, actualizar `docs/diagrams/`
  (Mermaid, convenciones §3-4).

## 4. Reportar bugs

Usa la plantilla de `docs/pruebas/qa-ejecucion.md` §5 (BUG-XX con pasos,
resultado esperado/actual, severidad, `request_id` si aplica) o abre un
issue describiendo: qué hacías, qué esperabas, qué pasó, evidencia
(captura/log).

## 5. Dudas

- ¿Qué documento leer primero? `docs/README.md` tiene la ruta sugerida
  por perfil.
- ¿Cómo entro al sistema? `docs/manuales/usuario.md` + credenciales en
  `secrets/credenciales.md` (gitignored).
