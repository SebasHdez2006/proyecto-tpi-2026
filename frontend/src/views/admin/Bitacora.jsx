import { useEffect, useState } from 'react'
import { api } from '../../api'
import { EmptyState, InlineNotice, LoadingBlock, StatusBadge } from '../../components/ui/Feedback.jsx'
import { PanelHeader } from '../../components/ui/Panel.jsx'

const EVENTOS_BITACORA = ['SESION_INICIADA', 'SESION_CREADA', 'CARNE_EMITIDO', 'CARTA_EMITIDA',
  'FOTO_CARGADA', 'FOTO_CONFIRMADA', 'TITULAR_CREADO', 'TITULAR_EDITADO', 'TITULAR_INACTIVADO',
  'CITA_RESERVADA', 'CITA_CANCELADA', 'DATOS_ACADEMICOS_EDITADOS']

export default function Bitacora() {
  const [bit, setBit] = useState(undefined)
  const [evento, setEvento] = useState('')
  const [total, setTotal] = useState(0)
  const [error, setError] = useState('')
  useEffect(() => {
    setBit(undefined)
    setError('')
    api.bitacora({ tamano: 50, evento: evento || undefined })
      .then((d) => { setBit(d.items); setTotal(d.total) })
      .catch((e) => { setBit([]); setError(e.message) })
  }, [evento])
  const tonoEvento = (ev) => ev?.includes('ERROR') || ev?.includes('FALL') ? 'danger'
    : ev?.includes('EMIT') || ev?.includes('CREAD') || ev?.includes('CONFIRM') ? 'success'
    : 'info'
  const actorTxt = (b) => b.actor_cuenta_id ? `cuenta #${b.actor_cuenta_id}`
    : b.actor_servicio_id ? `servicio #${b.actor_servicio_id}`
    : b.actor_sistema || 'sistema'
  return (
    <section className="panel-section">
      <PanelHeader
        title="Bitácora de auditoría"
        description="Eventos administrativos y operativos registrados por el sistema."
        actions={
          <div>
            <label className="form-label small mb-1" htmlFor="filtro-evento-bitacora">Filtrar evento</label>
            <select id="filtro-evento-bitacora" className="form-select form-select-sm" style={{ minWidth: 230 }}
                    value={evento} onChange={(e) => setEvento(e.target.value)}>
              <option value="">Todos los eventos</option>
              {EVENTOS_BITACORA.map((ev) => <option key={ev} value={ev}>{ev}</option>)}
            </select>
          </div>
        }
      />
      <div className="panel-body">
        <div className="d-flex justify-content-between align-items-center gap-2 flex-wrap mb-3">
          <p className="small text-muted mb-0">{total.toLocaleString('es')} eventos registrados</p>
          {evento && <StatusBadge value="Filtro activo" tone="info" />}
        </div>
        <InlineNotice type="danger">{error}</InlineNotice>
        {bit === undefined ? <LoadingBlock label="Cargando bitácora" lines={5} /> : (
          <>
            {!!bit.length && (
              <div className="table-responsive">
                <table className="table table-sm align-middle">
                  <thead><tr><th>Evento</th><th>Resultado</th><th>Entidad</th><th>Actor</th><th>Fecha</th><th>Request</th></tr></thead>
                  <tbody>
                    {bit.map((b) => (
                      <tr key={b.id}>
                        <td><StatusBadge value={b.evento} tone={tonoEvento(b.evento)} /></td>
                        <td>{b.resultado}</td>
                        <td>{b.entidad} {b.entidad_id}</td>
                        <td>{actorTxt(b)}</td>
                        <td className="small text-muted">{b.creado_en?.slice(0, 19).replace('T', ' ')}</td>
                        <td><code>{b.request_id?.slice(0, 8)}</code></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            {!bit.length && <EmptyState title="Sin eventos">No hay registros para el filtro seleccionado.</EmptyState>}
          </>
        )}
      </div>
    </section>
  )
}
