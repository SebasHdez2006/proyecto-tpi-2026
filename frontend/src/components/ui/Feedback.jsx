/**
 * Componentes de feedback reutilizables: badges de estado, avisos inline,
 * skeletons de carga y estados vacíos. Mantienen consistencia visual entre
 * las ~14 vistas del sistema.
 */

/**
 * Mapea el estado del dominio a un tono de color del design system.
 *
 * Estados del negocio → tono semántico:
 * - success: estados positivos/terminales (ACTIVO, CONFIRMADA, EMITIDO).
 * - warning: estados intermedios que requieren atención (CARGADA, PENDIENTE).
 * - danger: estados negativos (INACTIVO, RECHAZADA, CANCELADA).
 * - info: estados informativos (IMPRESO — ya emitido pero no entregado).
 * - neutral: cualquier estado no mapeado (fallback seguro).
 */
const STATUS_TONES = {
  ACTIVO: 'success', CONFIRMADA: 'success', EMITIDO: 'success', ATENDIDA: 'success',
  CARGADA: 'warning', PENDIENTE: 'warning',
  INACTIVO: 'danger', CANCELADA: 'neutral', RECHAZADA: 'danger', IMPRESO: 'info',
}

/** @returns {'success'|'warning'|'danger'|'info'|'neutral'} tono para un estado. */
export function statusTone(value) {
  return STATUS_TONES[String(value || '').toUpperCase()] || 'neutral'
}

/**
 * Badge de estado: muestra el texto del estado con el color de su tono.
 * @param {string} value - estado del dominio (ej. 'EMITIDO').
 * @param {string} [tone] - override del tono (si no se pasa, se deriva).
 * @param {ReactNode} [children] - texto alternativo (default: el propio value).
 */
export function StatusBadge({ value, children, tone }) {
  return <span className={`status-badge status-${tone || statusTone(value)}`}>{children || value || 'Sin estado'}</span>
}

/**
 * Aviso inline (info/warning/danger/success) para mensajes dentro de una vista.
 * @param {'info'|'warning'|'danger'|'success'} [type] - tipo visual.
 * @param {ReactNode} children - contenido; si es vacío no renderiza nada.
 */
export function InlineNotice({ type = 'info', children, className = '' }) {
  if (!children) return null
  // role='alert' para danger (interrumpe al lector de pantalla), 'status' para el resto.
  return <div className={`inline-notice ${type} ${className}`} role={type === 'danger' ? 'alert' : 'status'}>{children}</div>
}

/**
 * Skeleton de carga: líneas grises animadas mientras llegan los datos.
 * La primera línea es más corta y la última mediana (efecto "texto real").
 * @param {string} [label] - texto accesible para lectores de pantalla.
 * @param {number} [lines] - cantidad de líneas esqueleto (default 3).
 */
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

/**
 * Estado vacío: cuando una consulta no devuelve resultados.
 * @param {string} title - título del estado vacío.
 * @param {ReactNode} children - descripción.
 * @param {ReactNode} [action] - botón/acción opcional (ej. "Crear uno").
 */
export function EmptyState({ title, children, action }) {
  return (
    <div className="empty-state">
      <p className="empty-state-title">{title}</p>
      <p className="empty-state-text">{children}</p>
      {action && <div className="mt-3">{action}</div>}
    </div>
  )
}
