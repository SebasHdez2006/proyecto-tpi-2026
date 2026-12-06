/**
 * Vista "Emitir carta de egresado" (staff: ENCARGADO/ADMINISTRADOR).
 *
 * Flujo en 3 pasos (ProcessSteps):
 * 1. Buscar titular (SelectorTitular) → GET /titulares/{id}/elegibilidad.
 * 2. Validar requisitos: el backend devuelve elegibilidad con los 7
 *    requisitos ya evaluados; la vista los lista con Cumple/Pendiente y
 *    habilita "Emitir carta" solo si TODOS pasan:
 *    - Titular ACTIVO.
 *    - Calidad académica EGRESADO.
 *    - Carrera finalizada.
 *    - CUM entre 7.0 y 10.0.
 *    - Solvencia en Colecturía (disponible y solvente — RN-08).
 *    - Sin multas en Biblioteca (disponible y solvente).
 *    - Sin carta de egresado previa.
 * 3. Emitir documento: POST /cartas-egresado con idempotency_key
 *    (AJ-19: reintento no duplica) → carta emitida + PDF descargable.
 *
 * Muestra vista previa de la CartaHoja en miniatura durante la validación.
 */
import { useState } from 'react'
import { api } from '../../api'
import CartaHoja from '../../components/carta/CartaHoja.jsx'
import { InlineNotice, StatusBadge } from '../../components/ui/Feedback.jsx'
import { mensajeError } from '../../i18n/errores'
import { PanelHeader, ProcessSteps } from '../../components/ui/Panel.jsx'
import { nuevaIdemKey } from '../../lib/utils'
import SelectorTitular from './SelectorTitular.jsx'

export default function EmitirCarta() {
  const [eleg, setEleg] = useState(null)       // elegibilidad del titular elegido
  const [emitida, setEmitida] = useState(null) // carta recién emitida
  const [msg, setMsg] = useState('')           // mensaje inline
  const [idem, setIdem] = useState(nuevaIdemKey) // idempotency_key del intento

  /**
   * Consulta la elegibilidad del titular elegido (GET .../elegibilidad).
   * @param {object} t - titular del SelectorTitular.
   */
  const elegir = async (t) => {
    setEmitida(null); setMsg('')
    try { setEleg(await api.elegibilidad(t.id)) }
    catch (e) { setMsg(mensajeError(e)) }
  }

  /**
   * Emite la carta (POST /cartas-egresado) con la idempotency_key actual,
   * luego recarga la elegibilidad (ahora tiene carta → sinCarta=false) y
   * genera una nueva key para la próxima emisión.
   */
  const emitir = async () => {
    try {
      const c = await api.emitirCarta({ titular_id: eleg.titular.id, idempotency_key: idem })
      setEmitida(c); setIdem(nuevaIdemKey())
      setEleg(await api.elegibilidad(eleg.titular.id))
    } catch (e) { setMsg(mensajeError(e)) }
  }

  // Construye la lista de requisitos a partir de la elegibilidad del backend.
  // Cada item: {ok: boolean, texto: string} — ok=true cumple el requisito.
  const requisitos = []
  if (eleg) {
    const { titular, datos_academicos: d, solvencia, multas, carta } = eleg
    const activo = titular.estado === 'ACTIVO'
    const egresado = d?.calidad === 'EGRESADO'
    const finalizada = d?.carrera_finalizada === true
    const cumOk = d?.cum != null && d.cum >= 7.0 && d.cum <= 10.0
    // Solvencias: solo ok si el sistema respondió Y es solvente (RN-08).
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
  // Habilita la emisión solo si TODOS los requisitos pasan.
  const puede = eleg && requisitos.every((r) => r.ok)

  return (
    <section className="panel-section"><div className="panel-body">
      <PanelHeader
        title="Emitir carta de egresado"
        description="El sistema verifica calidad EGRESADO, carrera finalizada, CUM mínimo y solvencias antes de emitir."
      />
      {/* Paso 1: buscar titular (oculto una vez elegido o emitido). */}
      {!eleg && !emitida && (
        <>
          <ProcessSteps steps={['Buscar titular', 'Validar requisitos', 'Emitir documento']} current={eleg ? 1 : 0} />
          <SelectorTitular onElegir={elegir} />
        </>
      )}
      <InlineNotice type="info">{msg}</InlineNotice>
      {/* Paso 2: lista de requisitos + vista previa + botón emitir. */}
      {eleg && !emitida && (
        <div className="citas-layout">
          <div>
            <h2 className="h6">{eleg.titular.nombre_completo} <code className="small">{eleg.titular.identificador}</code></h2>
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
            <h2 className="h6">Vista previa</h2>
            {/* CartaHoja en mini: número "PENDIENTE" hasta emitir. */}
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
      {/* Paso 3: carta emitida con número, datos y enlace al PDF. */}
      {emitida && (
        <div className="citas-layout">
          <InlineNotice type="success" className="mt-0">
            <h2 className="h6">Carta emitida: <code>{emitida.numero}</code></h2>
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
