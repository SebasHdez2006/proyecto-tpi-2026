import { useState } from 'react'
import { api } from '../../api'
import CartaHoja from '../../components/carta/CartaHoja.jsx'
import { InlineNotice, StatusBadge } from '../../components/ui/Feedback.jsx'
import { PanelHeader, ProcessSteps } from '../../components/ui/Panel.jsx'
import { nuevaIdemKey } from '../../lib/utils'
import SelectorTitular from './SelectorTitular.jsx'

export default function EmitirCarta() {
  const [eleg, setEleg] = useState(null)
  const [emitida, setEmitida] = useState(null)
  const [msg, setMsg] = useState('')
  const [idem, setIdem] = useState(nuevaIdemKey)

  const elegir = async (t) => {
    setEmitida(null); setMsg('')
    try { setEleg(await api.elegibilidad(t.id)) }
    catch (e) { setMsg(`${e.status} ${e.message}`) }
  }
  const emitir = async () => {
    try {
      const c = await api.emitirCarta({ titular_id: eleg.titular.id, idempotency_key: idem })
      setEmitida(c); setIdem(nuevaIdemKey())
      setEleg(await api.elegibilidad(eleg.titular.id))
    } catch (e) { setMsg(`${e.status} ${e.code ? `[${e.code}] ` : ''}${e.message}`) }
  }

  const requisitos = []
  if (eleg) {
    const { titular, datos_academicos: d, solvencia, multas, carta } = eleg
    const activo = titular.estado === 'ACTIVO'
    const egresado = d?.calidad === 'EGRESADO'
    const finalizada = d?.carrera_finalizada === true
    const cumOk = d?.cum != null && d.cum >= 7.0 && d.cum <= 10.0
    const solvOk = solvencia?.disponible && solvencia.solvente
    const multOk = multas?.disponible && multas.solvente
    const sinCarta = !carta
    requisitos.push(
      { ok: activo, texto: 'Titular en estado Activo' },
      { ok: egresado, texto: `Calidad académica EGRESADO${d ? ` (actual: ${d.calidad})` : ' (sin datos académicos)'}` },
      { ok: finalizada, texto: 'Carrera finalizada' },
      { ok: cumOk, texto: `CUM entre 7.0 y 10.0${d?.cum != null ? ` (actual: ${d.cum})` : ''}` },
      { ok: solvOk, texto: solvencia?.disponible === false ? 'Colecturía no disponible' : 'Solvencia en Colecturía' },
      { ok: multOk, texto: multas?.disponible === false ? 'Biblioteca no disponible' : 'Sin multas en Biblioteca' },
      { ok: sinCarta, texto: carta ? `Ya tiene carta ${carta.numero}` : 'Sin carta de egresado previa' },
    )
  }
  const puede = eleg && requisitos.every((r) => r.ok)

  return (
    <section className="panel-section"><div className="panel-body">
      <PanelHeader
        title="Emitir carta de egresado"
        description="El sistema verifica calidad EGRESADO, carrera finalizada, CUM mínimo y solvencias antes de emitir."
      />
      {!eleg && !emitida && (
        <>
          <ProcessSteps steps={['Buscar titular', 'Validar requisitos', 'Emitir documento']} current={eleg ? 1 : 0} />
          <SelectorTitular onElegir={elegir} />
        </>
      )}
      <InlineNotice type="info">{msg}</InlineNotice>
      {eleg && !emitida && (
        <div className="citas-layout">
          <div>
            <h3 className="h6">{eleg.titular.nombre_completo} <code className="small">{eleg.titular.identificador}</code></h3>
            <ul className="list-group list-group-flush small mb-3">
              {requisitos.map((r) => (
                <li key={r.texto} className="list-group-item d-flex align-items-center gap-2 py-2 px-0">
                  <StatusBadge value={r.ok ? 'Cumple' : 'Pendiente'} tone={r.ok ? 'success' : 'warning'} />
                  <span className={r.ok ? '' : 'text-muted'}>{r.texto}</span>
                </li>
              ))}
            </ul>
            <div className="d-flex gap-2">
              <button className="btn btn-primary" disabled={!puede} onClick={emitir}>
                Emitir carta
              </button>
              <button className="btn btn-outline-secondary"
                      onClick={() => { setEleg(null); setEmitida(null); setMsg('') }}>Otro titular</button>
            </div>
          </div>
          <div>
            <h3 className="h6">Vista previa</h3>
            <CartaHoja
              mini
              nombre={eleg.titular.nombre_completo}
              identificador={eleg.titular.identificador}
              calidad={eleg.datos_academicos?.calidad}
              cum={eleg.datos_academicos?.cum}
              numero="PENDIENTE"
            />
          </div>
        </div>
      )}
      {emitida && (
        <div className="citas-layout">
          <InlineNotice type="success" className="mt-0">
            <h3 className="h6">Carta emitida: <code>{emitida.numero}</code></h3>
            <p className="small mb-2">Calidad: {emitida.calidad_al_emitir} · CUM: {emitida.cum_al_emitir} · {emitida.fecha_emision?.slice(0, 10)}</p>
            <a className="btn btn-primary btn-sm" target="_blank" rel="noreferrer"
               href={api.cartaDocumento(emitida.numero)}>Ver documento</a>
            <button className="btn btn-outline-secondary btn-sm ms-2"
                    onClick={() => { setEmitida(null); setEleg(null) }}>Nueva carta</button>
          </InlineNotice>
          <CartaHoja
            nombre={eleg?.titular?.nombre_completo}
            identificador={eleg?.titular?.identificador}
            calidad={emitida.calidad_al_emitir}
            cum={emitida.cum_al_emitir}
            numero={emitida.numero}
            fechaEmision={emitida.fecha_emision}
          />
        </div>
      )}
    </div></section>
  )
}
