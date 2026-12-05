import { Component } from 'react'

// Sin boundary, un error de render en cualquier vista deja la app en blanco.
export default class ErrorBoundary extends Component {
  constructor(props) { super(props); this.state = { error: null } }
  static getDerivedStateFromError(error) { return { error } }
  render() {
    if (this.state.error) {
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
