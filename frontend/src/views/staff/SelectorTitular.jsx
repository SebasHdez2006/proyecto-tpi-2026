import { useState } from 'react'
import { api } from '../../api'
import { StatusBadge } from '../../components/ui/Feedback.jsx'
import { mensajeError } from '../../i18n/errores'

export default function SelectorTitular({ onElegir, placeholder = 'Identificador o nombre del titular' }) {
  const [q, setQ] = useState('')
  const [items, setItems] = useState([])
  const [msg, setMsg] = useState('')
  const buscar = async (e) => {
    e?.preventDefault()
    try {
      const d = await api.titulares({ q, tamano: 8 })
      setItems(d.items || [])
      setMsg('')
    } catch (e2) { setMsg(mensajeError(e2)) }
  }
  return (
    <div className="mb-3">
      <form className="d-flex gap-2 align-items-end flex-wrap" onSubmit={buscar}>
        <div style={{ maxWidth: 360, flex: '1 1 240px' }}>
          <label className="form-label small" htmlFor="selector-titular-busqueda">Buscar titular</label>
          <input id="selector-titular-busqueda" className="form-control"
                 placeholder={placeholder} value={q} onChange={(e) => setQ(e.target.value)} />
        </div>
        <button type="submit" className="btn btn-outline-primary">Buscar</button>
      </form>
      {msg && <p className="small text-danger mt-1 mb-0">{msg}</p>}
      {!!items.length && (
        <ul className="list-group list-group-flush small mt-2" style={{ maxWidth: 560 }}>
          {items.map((t) => (
            <li key={t.id} className="list-group-item py-2">
              <button type="button" className="btn btn-link p-0 text-start text-decoration-none" style={{ color: 'inherit' }}
                      onClick={() => { onElegir(t); setItems([]) }}>
                <code>{t.identificador}</code> · {t.nombre_completo} · {t.tipo}
              </button>
              <StatusBadge value={t.estado} />
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
