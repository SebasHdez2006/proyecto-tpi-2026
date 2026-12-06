/**
 * Vista "Citas" (estudiante) — reserva de franjas para fotografía.
 *
 * Flujo: el estudiante ve sus citas existentes (izquierda) y las franjas
 * disponibles agrupadas por día (derecha, tabs por fecha). Al reservar:
 * POST /citas con franja_id → cita CONFIRMADA con comprobante.
 *
 * Manejo de errores de negocio:
 * - ERR_SIN_CUPO: la franja se llenó entre la carga y el clic → recarga
 *   franjas y avisa que elija otro horario.
 * - ERR_CITA_DUPLICADA: ya tiene una vigente → debe cancelarla antes.
 * - Solo citas CONFIRMADA pueden cancelarse (POST /citas/{id}/cancelar).
 */
import { useCallback, useEffect, useMemo, useState } from 'react'
import { api } from '../../api'
import { EmptyState, InlineNotice, LoadingBlock, StatusBadge } from '../../components/ui/Feedback.jsx'
import { PanelHeader } from '../../components/ui/Panel.jsx'
import { mensajeError } from '../../i18n/errores'
import { fmtFecha, fmtHora } from '../../lib/formatos'

export default function Citas() {
  const [franjas, setFranjas] = useState(undefined)  // franjas disponibles
  const [citas, setCitas] = useState(undefined)      // citas del usuario
  const [msg, setMsg] = useState(null)               // {type, text}
  const [accion, setAccion] = useState('')           // 'reservar-X'|'cancelar-X' en vuelo
  const [confirmada, setConfirmada] = useState(null) // resumen de la última reserva
  const [dia, setDia] = useState(null)               // fecha activa del selector

  /** Carga franjas disponibles y citas del usuario en paralelo. */
  const cargar = useCallback(() => {
    api.franjas().then((d) => setFranjas(d.items)).catch((e) => {
      setFranjas([])
      setMsg({ type: 'danger', text: mensajeError(e) })
    })
    api.misCitas().then((d) => setCitas(d.items)).catch(() => setCitas([]))
  }, [])
  useEffect(cargar, [cargar])

  // Índice franja_id → franja, para resolver fecha/hora de cada cita.
  const franjaPorId = useMemo(
    () => Object.fromEntries((franjas || []).map((f) => [f.id, f])),
    [franjas],
  )
  // Días únicos con franjas, ordenados; el activo es el primero por defecto.
  const dias = useMemo(
    () => [...new Set((franjas || []).map((f) => f.fecha))].sort(),
    [franjas],
  )
  const diaActivo = dia && dias.includes(dia) ? dia : dias[0]
  const franjasDelDia = useMemo(
    () => (franjas || []).filter((f) => f.fecha === diaActivo),
    [franjas, diaActivo],
  )

  /**
   * Reserva una franja (POST /citas).
   * @param {string} fid - id de la franja.
   */
  const reservar = async (fid) => {
    setAccion(`reservar-${fid}`)
    setMsg(null)
    setConfirmada(null)
    try {
      const c = await api.crearCita(fid)
      // Enriquece la cita con fecha/hora de la franja para el resumen.
      const f = franjaPorId[fid]
      setConfirmada({ ...c, fecha: f?.fecha, hora_inicio: f?.hora_inicio, hora_fin: f?.hora_fin })
      setMsg({ type: 'success', text: 'Cita confirmada.' })
      cargar()
    } catch (e) {
      if (e.code === 'ERR_SIN_CUPO') {
        // Carrera contra el cupo: recarga franjas para mostrar el estado real.
        setMsg({ type: 'warning', text: 'Ese horario se acaba de llenar. Elige otro.' })
        api.franjas().then((d) => setFranjas(d.items)).catch(() => {})
      } else if (e.code === 'ERR_CITA_DUPLICADA') {
        setMsg({ type: 'warning', text: 'Ya tienes una cita vigente. Cancélala antes de reservar otra.' })
        cargar()
      } else {
        setMsg({ type: 'danger', text: mensajeError(e) })
      }
    } finally { setAccion('') }
  }

  /** Cancela una cita CONFIRMADA (POST /citas/{id}/cancelar). */
  const cancelar = async (cid) => {
    setAccion(`cancelar-${cid}`)
    setMsg(null)
    try {
      await api.cancelarCita(cid)
      setMsg({ type: 'success', text: 'Cita cancelada.' })
      cargar()
    } catch (e) { setMsg({ type: 'danger', text: mensajeError(e) }) }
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
        {/* Resumen de la reserva exitosa (comprobante + horario). */}
        {confirmada && (
          <div className="cita-resumen" role="status">
            <strong>Cita confirmada</strong> · <code>{confirmada.comprobante}</code>
            <div className="small mt-1">
              {fmtFecha(confirmada.fecha)}, {fmtHora(confirmada.hora_inicio)} a {fmtHora(confirmada.hora_fin)}
            </div>
          </div>
        )}
        <div className="citas-layout">
          {/* Columna izquierda: citas del usuario con su estado y cancelar. */}
          <div>
            <h2 className="h6">Mis citas</h2>
            {citas === undefined ? <LoadingBlock label="Cargando citas" lines={2} /> : (
              citas.length ? (
                citas.map((c) => {
                  const f = franjaPorId[c.franja_id]
                  return (
                    <div className="cita-card" key={c.id}>
                      <div className="cita-card-main">
                        <div className="cita-card-fecha">{f ? `${fmtFecha(f.fecha)}, ${fmtHora(f.hora_inicio)} a ${fmtHora(f.hora_fin)}` : `Franja ${c.franja_id}`}</div>
                        <div className="cita-card-comprobante">{c.comprobante}</div>
                      </div>
                      <span className="d-flex align-items-center gap-2">
                        <StatusBadge value={c.estado} />
                        {c.estado === 'CONFIRMADA' && (
                          <button type="button" className="btn btn-outline-danger btn-sm" disabled={accion === `cancelar-${c.id}`} onClick={() => cancelar(c.id)}>
                            {accion === `cancelar-${c.id}` ? 'Cancelando…' : 'Cancelar'}
                          </button>
                        )}
                      </span>
                    </div>
                  )
                })
              ) : (
                <EmptyState title="Sin citas registradas">Reserva una franja disponible para continuar con el proceso.</EmptyState>
              )
            )}
          </div>
          {/* Columna derecha: franjas del día activo con cupo restante. */}
          <div>
            <h2 className="h6">Franjas disponibles</h2>
            {franjas === undefined ? <LoadingBlock label="Cargando franjas" lines={3} /> : (
              <>
                {!!dias.length && (
                  <div className="dia-tabs" role="group" aria-label="Elegir día">
                    {dias.map((d) => (
                      <button key={d} type="button" className="dia-tab"
                        aria-pressed={d === diaActivo} onClick={() => setDia(d)}>
                        {fmtFecha(d)}
                      </button>
                    ))}
                  </div>
                )}
                {!!franjasDelDia.length && franjasDelDia.map((f) => (
                  <div className={`franja-item ${f.disponibles <= 0 ? 'is-agotada' : ''}`} key={f.id}>
                    <span>{fmtHora(f.hora_inicio)} a {fmtHora(f.hora_fin)}</span>
                    <span className="d-flex align-items-center gap-2">
                      <span className="small text-muted">
                        {f.disponibles > 0 ? `Quedan ${f.disponibles} lugar${f.disponibles === 1 ? '' : 'es'}` : 'Agotado'}
                      </span>
                      <button type="button" className="btn btn-primary btn-sm" disabled={f.disponibles <= 0 || accion === `reservar-${f.id}`} onClick={() => reservar(f.id)}>
                        {accion === `reservar-${f.id}` ? 'Reservando…' : 'Reservar'}
                      </button>
                    </span>
                  </div>
                ))}
                {!franjasDelDia.length && (
                  <EmptyState title="Sin franjas este día">No hay horarios publicados para la fecha seleccionada.</EmptyState>
                )}
                {!franjas.length && (
                  <EmptyState title="Sin franjas programadas">No hay horarios publicados por el momento.</EmptyState>
                )}
              </>
            )}
          </div>
        </div>
      </div>
    </section>
  )
}
