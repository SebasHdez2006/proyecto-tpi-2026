/**
 * Componentes estructurales de panel: encabezado con título/acciones,
 * controles de paginación y pasos de un trámite en curso.
 */

/**
 * Encabezado de sección/panel: título + descripción opcional + acciones
 * (botones) alineadas a la derecha.
 * @param {string} title - título del panel (h1).
 * @param {string} [description] - subtítulo descriptivo.
 * @param {ReactNode} [actions] - botones/controles de la derecha.
 * @param {string} [id] - id para aria-labelledby de la sección.
 */
export function PanelHeader({ title, description, actions, id }) {
  return (
    <div className="panel-header">
      <div>
        <h1 className="panel-title" id={id}>{title}</h1>
        {description && <p className="panel-description">{description}</p>}
      </div>
      {actions && <div className="d-flex align-items-center gap-2 flex-wrap">{actions}</div>}
    </div>
  )
}

/**
 * Controles de paginación "Anterior / Página X de Y / Siguiente".
 *
 * La paginación es 0-based internamente (pagina=0 es la primera página) —
 * convención de las APIs de la app. Solo se renderiza si hay más de una
 * página (total > porPagina); con una sola página no muestra nada.
 *
 * @param {number} pagina - página actual (0-based).
 * @param {number} total - total de resultados en todas las páginas.
 * @param {number} porPagina - resultados por página.
 * @param {(n: number) => void} onChange - callback con la nueva página.
 */
export function PaginationControls({ pagina, total, porPagina, onChange }) {
  const totalPaginas = Math.max(1, Math.ceil(total / porPagina))
  if (total <= porPagina) return null
  return (
    <div className="pagination-controls" aria-label="Paginación de resultados">
      <button type="button" className="btn btn-outline-secondary btn-sm" disabled={pagina === 0} onClick={() => onChange(pagina - 1)}>Anterior</button>
      <span className="small text-muted">Página {pagina + 1} de {totalPaginas} · {total} resultado(s)</span>
      <button type="button" className="btn btn-outline-secondary btn-sm" disabled={pagina >= totalPaginas - 1} onClick={() => onChange(pagina + 1)}>Siguiente</button>
    </div>
  )
}

/**
 * Indicador de pasos de un trámite en curso (ej. flujo de cita:
 * reservar → confirmar → asistir).
 *
 * @param {string[]} steps - etiquetas de cada paso en orden.
 * @param {number} current - índice del paso actual (0-based); los pasos
 *   anteriores se marcan 'done' (completados), el actual 'current'.
 */
export function ProcessSteps({ steps, current }) {
  return (
    <ol className="process-steps" aria-label="Progreso del trámite">
      {steps.map((label, index) => {
        const state = index < current ? 'done' : index === current ? 'current' : ''
        return (
          <li key={label} className={`process-step ${state}`} aria-current={index === current ? 'step' : undefined}>
            <span className="process-step-number">{index + 1}</span>
            <span className="process-step-label">{label}</span>
          </li>
        )
      })}
    </ol>
  )
}
