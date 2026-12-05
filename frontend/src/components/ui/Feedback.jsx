const STATUS_TONES = {
  ACTIVO: 'success', CONFIRMADA: 'success', EMITIDO: 'success', ATENDIDA: 'success',
  CARGADA: 'warning', PENDIENTE: 'warning',
  INACTIVO: 'danger', CANCELADA: 'neutral', RECHAZADA: 'danger', IMPRESO: 'info',
}

export function statusTone(value) {
  return STATUS_TONES[String(value || '').toUpperCase()] || 'neutral'
}

export function StatusBadge({ value, children, tone }) {
  return <span className={`status-badge status-${tone || statusTone(value)}`}>{children || value || 'Sin estado'}</span>
}

export function InlineNotice({ type = 'info', children, className = '' }) {
  if (!children) return null
  return <div className={`inline-notice ${type} ${className}`} role={type === 'danger' ? 'alert' : 'status'}>{children}</div>
}

export function LoadingBlock({ label = 'Cargando información', lines = 3 }) {
  return (
    <div className="skeleton-block" role="status" aria-live="polite">
      <div className="loading-label">{label}</div>
      {Array.from({ length: lines }).map((_, i) => (
        <div key={i} className={`skeleton-line ${i === 0 ? 'short' : i === lines - 1 ? 'medium' : ''}`} />
      ))}
    </div>
  )
}

export function EmptyState({ title, children, action }) {
  return (
    <div className="empty-state">
      <p className="empty-state-title">{title}</p>
      <p className="empty-state-text">{children}</p>
      {action && <div className="mt-3">{action}</div>}
    </div>
  )
}
