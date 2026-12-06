/**
 * ErrorBoundary — captura errores de renderizado de sus hijos.
 *
 * Sin boundary, un error de React en cualquier vista deja la app en blanco
 * (pantalla vacía, sin feedback). Con este wrapper, el error queda contenido
 * en esa sección: se muestra un mensaje y un botón para recargar la app.
 *
 * Uso en App.jsx: <ErrorBoundary key={vista}>{renderVista()}</ErrorBoundary>
 * El `key` hace que al cambiar de vista el boundary se reinicie limpio.
 */
import { Component } from 'react'

export default class ErrorBoundary extends Component {
  constructor(props) { super(props); this.state = { error: null } }

  /** React llama a este método cuando un hijo lanza un error en render/effect. */
  static getDerivedStateFromError(error) { return { error } }

  render() {
    if (this.state.error) {
      // Error capturado: fallback con mensaje y botón de recarga completa.
      return (
        <div className="card"><div className="card-body text-center py-5">
          <h2 className="h5 mb-2">Esta vista no pudo cargarse</h2>
          <p className="text-muted small mb-3">{String(this.state.error?.message || this.state.error)}</p>
          <button className="btn btn-primary btn-sm"
                  onClick={() => { this.setState({ error: null }); location.reload() }}>
            Recargar aplicación
          </button>
        </div></div>
      )
    }
    return this.props.children
  }
}
