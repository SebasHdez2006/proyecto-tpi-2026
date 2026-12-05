# Procedimiento 18 — Post-mortem blameless (plantilla)

> Caso: ocurrió un incidente que afectó el servicio (caída, pérdida de
> datos, indisponibilidad durante una demo) y hay que analizarlo para
> aprender — **sin culpar a nadie**. Este documento es la plantilla; se
> copia por cada incidente.

## Cuándo usarlo

- Cualquier incidente con impacto real: servicio caído >15 min, datos
  perdidos/corruptos, demo fallida por causa técnica.
- **No** para fallos triviales ya resueltos con un reinicio (eso va en el
  registro del equipo o en `bitacora_auditoria` si aplica).

## Reglas del post-mortem blameless

1. El análisis es sobre **el sistema y los procesos**, no sobre las
   personas. "X no reinició el servicio" → "el runbook no tenía paso de
   verificación post-arranque".
2. Se documenta la **línea de tiempo** con horas reales.
3. Toda acción correctiva lleva **responsable y fecha**.
4. Se guarda en `docs/incidentes/AAAAMM-DD-titulo.md` (crear la carpeta
   si es el primero) y se enlaza desde aquí si se repite un patrón.

## Plantilla (copiar y rellenar)

```markdown
# Post-mortem — <título corto> (<fecha>)

| Campo | Valor |
|---|---|
| Incidente | INC-AAAA-NN |
| Severidad | 🔴 Total / 🟠 Degradado / 🟡 Menor |
| Duración | inicio → resolución |
| Detectado por | usuario/docente/monitoreo manual |
| Autor | <nombre> |

## Resumen ejecutivo
<2-3 líneas: qué pasó y qué impacto tuvo>

## Línea de tiempo (hora local)
| Hora | Evento |
|---|---|
| HH:MM | Síntoma reportado / detectado |
| HH:MM | Acción tomada |
| HH:MM | Causa raíz identificada |
| HH:MM | Servicio restaurado |
| HH:MM | Verificación post-fix |

## Impacto
- Usuarios afectados: <n / todos / ninguno>
- Datos afectados: <sí/no + alcance>
- Trámites/demo afectados: <lista>

## Causa raíz
<La causa técnica real, no el síntoma. Usar los 5 porqués si hace falta.>

## Contribuyentes
<Factores que lo agrandaron: doc desactualizada, paso manual, SPOF…>

## Qué salió bien
<Lo que funcionó: el runbook X evitó Y, la bitácora registró Z…>

## Acciones correctivas
| Acción | Tipo | Responsable | Fecha | Estado |
|---|---|---|---|---|
| <p.ej. añadir healthcheck al servicio X> | preventivo | | | pendiente |
| <p.ej. actualizar proc.06 con el paso Y> | proceso | | | pendiente |
| <p.ej. documentar el riesgo en riesgos.md> | documentación | | | pendiente |

## Seguimiento
- Revisar en la próxima retrospectiva del equipo.
- Si la acción es de código: issue/commit referenciando INC-AAAA-NN.
```

## Ejemplo de mapeo incidente → acción

| Si el incidente fue… | Acción típica |
|---|---|
| PC servidor apagado en demo | Checklist pre-demo (proc. 07/17) + política de suspensión de Windows |
| VPN caída | Procedimiento 06 §1 + comunicación al grupo antes de la demo |
| Postgres/Redis caído | Healthcheck en compose + runbook de restore (proc. 09) |
| IdP caído | Plan B STUB documentado (riesgos.md §4, proc. 02) |
| Puerto ocupado | `deploy/.env` explícito + nota en infraestructura-red.md |
