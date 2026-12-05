import { useCallback, useEffect, useState } from 'react'
import { api } from '../../api'
import { EmptyState, InlineNotice, LoadingBlock, StatusBadge } from '../../components/ui/Feedback.jsx'
import { PanelHeader } from '../../components/ui/Panel.jsx'

export default function Citas() {
  const [franjas, setFranjas] = useState(undefined)
  const [citas, setCitas] = useState(undefined)
  const [msg, setMsg] = useState(null)
  const [accion, setAccion] = useState('')
  const cargar = useCallback(() => {
    api.franjas().then((d) => setFranjas(d.items)).catch((e) => {
      setFranjas([])
      setMsg({ type: 'danger', text: e.message })
    })
    api.misCitas().then((d) => setCitas(d.items)).catch(() => setCitas([]))
  }, [])
  useEffect(cargar, [cargar])
  const reservar = async (fid) => {
    setAccion(`reservar-${fid}`)
    setMsg(null)
    try {
      await api.crearCita(fid)
      setMsg({ type: 'success', text: 'Cita confirmada.' })
      cargar()
    } catch (e) { setMsg({ type: 'danger', text: e.message }) }
    finally { setAccion('') }
  }
  const cancelar = async (cid) => {
    setAccion(`cancelar-${cid}`)
    setMsg(null)
    try {
      await api.cancelarCita(cid)
      setMsg({ type: 'success', text: 'Cita cancelada.' })
      cargar()
    } catch (e) { setMsg({ type: 'danger', text: e.message }) }
    finally { setAccion('') }
  }
  return (
    <section className="panel-section">
      <PanelHeader
        title="Citas para fotografía"
        description="Reserva una franja para la toma o confirmación presencial de fotografía."
      />
      <div className="panel-body">
        <InlineNotice type={msg?.type}>{msg?.text}</InlineNotice>
        <div className="row g-4">
          <div className="col-lg-6">
            <h3 className="h6">Mis citas</h3>
            {citas === undefined ? <LoadingBlock label="Cargando citas" lines={2} /> : (
              <ul className="list-group">
                {citas.map((c) => (
                  <li key={c.id} className="list-group-item d-flex justify-content-between align-items-center gap-2 flex-wrap">
                    <span><code>{c.comprobante}</code>, franja {c.franja_id}</span>
                    <span className="d-flex align-items-center gap-2">
                      <StatusBadge value={c.estado} />
                      {c.estado === 'CONFIRMADA' && (
                        <button type="button" className="btn btn-outline-danger btn-sm" disabled={accion === `cancelar-${c.id}`} onClick={() => cancelar(c.id)}>
                          {accion === `cancelar-${c.id}` ? 'Cancelando...' : 'Cancelar'}
                        </button>
                      )}
                    </span>
                  </li>
                ))}
                {!citas.length && <li className="list-group-item"><EmptyState title="Sin citas registradas">Reserva una franja disponible para continuar con el proceso.</EmptyState></li>}
              </ul>
            )}
          </div>
          <div className="col-lg-6">
            <h3 className="h6">Franjas disponibles</h3>
            {franjas === undefined ? <LoadingBlock label="Cargando franjas" lines={3} /> : (
              <ul className="list-group">
                {franjas.map((f) => (
                  <li key={f.id} className="list-group-item d-flex justify-content-between align-items-center gap-2 flex-wrap">
                    <span>{f.fecha}, {String(f.hora_inicio).slice(0, 5)} a {String(f.hora_fin).slice(0, 5)}</span>
                    <span className="d-flex align-items-center gap-2">
                      <StatusBadge value={f.disponibles > 0 ? 'Disponible' : 'Agotado'} tone={f.disponibles > 0 ? 'success' : 'danger'}>{f.disponibles}/{f.cupo_max} cupos</StatusBadge>
                      <button type="button" className="btn btn-primary btn-sm" disabled={f.disponibles <= 0 || accion === `reservar-${f.id}`} onClick={() => reservar(f.id)}>
                        {accion === `reservar-${f.id}` ? 'Reservando...' : 'Reservar'}
                      </button>
                    </span>
                  </li>
                ))}
                {!franjas.length && <li className="list-group-item"><EmptyState title="Sin franjas programadas">No hay horarios publicados por el momento.</EmptyState></li>}
              </ul>
            )}
          </div>
        </div>
      </div>
    </section>
  )
}
