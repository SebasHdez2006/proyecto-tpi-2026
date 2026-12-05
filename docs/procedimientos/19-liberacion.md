# Procedimiento 19 — Liberación de versión (go/no-go + notas)

> Caso: hay que desplegar una versión nueva al servidor (o a internet) y
> decidir formalmente si se procede. Combina el **checklist go/no-go**
> previo, las **notas de versión** y el **plan de reversión**. Para el
> paso a paso técnico del despliegue ver [`10-actualizacion.md`](10-actualizacion.md);
> para imágenes y rollback [`11-imagenes-docker.md`](11-imagenes-docker.md).

## 0. El modelo

```mermaid
flowchart LR
    DEV["Cambios en main"] --> TEST["Suites + humo + k6"]
    TEST --> GO{"Go/No-Go<br/>(§2)"}
    GO -->|"NO-GO"| FIX["Corregir / posponer"]
    GO -->|"GO"| DEP["Deploy proc.10<br/>+ verificación proc.10 §4"]
    DEP --> REL["Release notes en CHANGELOG.md"]
    DEP -.->|"falla"| RB["Rollback proc.11 §rollback"]
```

## 1. Antes del go/no-go — preparación

- [ ] Todos los cambios están en `main` y el servidor hará `git pull`.
- [ ] **Respaldo previo**: dump de Postgres (proc. 10 §1 / proc. 09).
- [ ] Tag de la imagen actual anotado para rollback (`docker images`).
- [ ] `CHANGELOG.md` actualizado con lo que entra en esta versión.
- [ ] Si hay migración Alembic nueva: probada en local
  (`alembic upgrade head` + smoke).
- [ ] Si hay variables de entorno nuevas: plantillas `env/.env.*`
  actualizadas y `deploy/env/.env` del servidor revisado.

## 2. Checklist go/no-go

### Funcional
- [ ] `pytest tests/unit -v` → verde sobre BD sembrada.
- [ ] `tests/e2e/smoke_e2e.sh` → flujo completo OK.
- [ ] Login OIDC funciona (o STUB si `IDENTIDAD_API_URL` vacío).
- [ ] Flujos críticos del negocio sin regresión: expediente, foto,
  cita, emisión de carné, carta de egresado.

### No funcional
- [ ] `npm run build` del frontend OK (PWA genera `sw.js` + manifest).
- [ ] Balanceo: `/api/v1/info` rota `app1/2/3` tras el deploy.
- [ ] Health: `/api/v1/health` → `ok`.
- [ ] k6 `nodes.js` sin errores si es ventana de carga.

### Operación
- [ ] Checklist post-despliegue de [despliegue.md](../manuales/despliegue.md) §11 listo
  para ejecutar justo después.
- [ ] Plan de rollback claro (tag de imagen anterior + `git revert` si
  aplica) y **alguien designado** para ejecutarlo.
- [ ] Ventana acordada: fuera de la demo/defensa si es posible.

### Decisión

| Resultado | Acción |
|---|---|
| Todo ✅ | **GO** → ejecutar proc. 10 y luego §3 |
| Algo 🟡 menor y con workaround | GO condicionado: documentar el workaround y el issue |
| Algo 🔴 sin workaround | **NO-GO** → corregir o posponer; avisar al equipo |

## 3. Notas de versión (release notes)

Formato Keep a Changelog — añadir entrada en `CHANGELOG.md`:

```markdown
## [AAAA-MM-DD] — <nombre corto>

### Added
- <novedad visible para el usuario>

### Fixed
- <corrección>

### Changed
- <cambio de comportamiento/configuración>
```

Reglas:
- Lenguaje **de usuario** en lo posible ("la foto ya no se pierde al
  recargar"), técnico solo si el público es el equipo.
- Mencionar **cambios de `.env` requeridos** — es la causa #1 de fallos
  post-deploy.
- Mencionar migraciones Alembic incluidas.

## 4. Post-liberación

- [ ] Ejecutar checklist post-despliegue ([despliegue.md](../manuales/despliegue.md) §11).
- [ ] Verificar `/api/v1/info` rota nodos y `/api/v1/health` ok.
- [ ] Probar el flujo más crítico a mano (login + un trámite).
- [ ] Si falló: rollback inmediato (proc. 11) y post-mortem (proc. 18).
- [ ] Cerrar la entrada del CHANGELOG con la fecha real de deploy.
