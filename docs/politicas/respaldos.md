# Política de respaldos y recuperación

> Estado: **En revisión**. Reglas de qué se respalda, cada cuánto, dónde y
> cómo se restaura. El procedimiento ejecutable está en
> [`../procedimientos/09-respaldo-y-restauracion.md`](../procedimientos/09-respaldo-y-restauracion.md);
> los riesgos de pérdida de datos en
> [`../manuales/riesgos.md`](../manuales/riesgos.md) §9.

## 1. Qué se respalda

| Activo | Importancia | Método | Frecuencia |
|---|---|---|---|
| **PostgreSQL** (trámites, cuentas, bitácora, fotos-metadata) | 🔴 Crítico — único estado no reproducible | `pg_dump -F c` por volumen `deploy_postgres-data` | Antes de cada despliegue + semanal mínimo + antes de la defensa |
| **`fotografia_archivos`** (binarios de fotos) | 🔴 Crítico — dentro de Postgres (bytea/tabla) | Incluido en el `pg_dump` | Con la BD |
| **`database/stubs/stubs_map.json`** | 🟡 Regenerable | El seed lo recrea; además está en git | Continuo (versionado) |
| **`deploy/env/.env`, `deploy/.env`, `launcher/config.json`** | 🟠 Configuración | Copia manual al gestor del equipo | Al cambiar |
| **Redis** (sesiones, rate-limit) | 🟢 Desechable | **No se respalda** — las sesiones se recrean al re-login; AOF es solo para reinicios del contenedor | No aplica |
| **Certificados `deploy/certs/`** | 🟠 | Copia al gestor del equipo | Al renovarlos |
| **Volúmenes Docker** | — | Se respaldan **los datos** (dump), no los volúmenes en frío | — |

## 2. Dónde se guardan los respaldos

- Carpeta `deploy/backups/` (local del servidor) **+ copia externa**
  (otro equipo del grupo, USB o nube del equipo) — nunca solo en el mismo
  disco que la BD.
- Los dumps pueden contener **datos personales** → mismo nivel de
  confidencialidad que la BD (`politicas/README.md` §Clasificación).
- Nombrado: `tpi115_YYYYMMDD_HHMM.dump` (+ tag de versión si existe).

## 3. Retención

| Tipo | Retención |
|---|---|
| Dump pre-despliegue | Hasta verificar que la versión nueva es estable (mínimo 7 días) |
| Dump semanal | Últimas 4 semanas rodantes |
| Dump pre-defensa | Hasta terminar la defensa + 1 semana |
| Dumps con incidente | Conservar hasta cerrar el post-mortem (proc. 18) |

## 4. Restauración (resumen — detalle en proc. 09)

```sh
# Sobre una BD vacía del mismo esquema:
docker compose exec -T postgres pg_restore -U tpi115 -d tpi115 --clean < backup.dump
# o con psql para dumps de texto:
docker compose exec -T postgres psql -U tpi115 -d tpi115 < backup.sql
```

- **Prueba de restauración**: hacerla al menos una vez antes de la
  defensa (un backup no probado no es un backup).
- **Reseteo a datos de prueba**: si se corrompen los datos de demo, el
  seed regenera todo (TRUNCATE + reseed) — es la ruta rápida de
  recuperación, no la de producción.

## 5. Objetivos (RTO/RPO orientativos)

| Escenario | RTO | RPO |
|---|---|---|
| Corrupción de datos con dump reciente | < 30 min | Pérdida ≤ 1 semana de trámites (o ≤ último dump pre-deploy) |
| Pérdida total del equipo | Horas (reinstalar en otro equipo del grupo con el repo + `.env` respaldado) | Último dump externo |
| Sesiones perdidas (Redis) | Inmediato | N/A — los usuarios reingresan |

## 6. Relación con otros documentos

- Procedimiento ejecutable: [09-respaldo-y-restauracion.md](../procedimientos/09-respaldo-y-restauracion.md)
- Riesgo R9 (pérdida de datos): [riesgos.md](../manuales/riesgos.md) §9
- Post-incidente: [18-postmortem.md](../procedimientos/18-postmortem.md)
