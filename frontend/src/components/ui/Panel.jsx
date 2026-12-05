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
