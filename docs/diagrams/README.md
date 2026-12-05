# Diagramas del sistema

> Estado: **En revisión**. Diagramas **tal como está construido** el sistema
> (verificados contra el código y `deploy/`). Para las vistas de diseño de la
> etapa del curso ver [`../curso/etapas/diseño_y_pruebas_informe_final.md`](../curso/etapas/diseño_y_pruebas_informe_final.md);
> para el modelo de datos tabular ver [`../tecnico/base-de-datos.md`](../tecnico/base-de-datos.md).

Las convenciones de dibujo (simbología Mermaid, UML, numeración y estados de
los documentos) están en [`../convenciones.md`](../convenciones.md).

## Índice

| Archivo | Diagramas | Tipo |
|---|---|---|
| [`01-contexto.md`](01-contexto.md) | Contexto del sistema | C4 — nivel 1 (contexto) |
| [`02-contenedores.md`](02-contenedores.md) | Contenedores y tecnologías | C4 — nivel 2 (contenedores) |
| [`03-componentes.md`](03-componentes.md) | Componentes internos backend y frontend | C4 — nivel 3 (componentes) |
| [`04-despliegue.md`](04-despliegue.md) | Topología física y puertos | Despliegue |
| [`05-casos-de-uso.md`](05-casos-de-uso.md) | Actores y funcionalidades | UML — casos de uso |
| [`06-secuencias.md`](06-secuencias.md) | Login OIDC, petición autenticada, emisión de carné | UML — secuencia |
| [`07-actividad-estados.md`](07-actividad-estados.md) | Flujo del trámite de carné; ciclo de vida de entidades | UML — actividad y estados |
| [`08-der.md`](08-der.md) | Modelo entidad-relación | DER (crow's foot lógico / `erDiagram`) |

## Notas

- Todos los diagramas son **código Mermaid** versionado en Git: se pueden
  previsualizar en GitHub, en el IDE o con cualquier renderizador Mermaid.
- Los diagramas describen el estado **real**; si el sistema cambia, el
  diagrama cambia en el mismo commit (regla de `convenciones.md` §1).
