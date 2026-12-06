/**
 * Vista "Generar carné" (staff) — emisión del documento institucional.
 *
 * Flujo en 4 pasos (ProcessSteps):
 * 1. Buscar titular (SelectorTitular) → GET /titulares/{id}/elegibilidad.
 * 2. Verificar requisitos: la elegibilidad del backend trae titular, foto,
 *    solvencias (Colecturía/Biblioteca), derecho_carne y carné actual.
 *    La vista calcula `bloqueos` — lista de impedimentos que deshabilitan
 *    la emisión:
 *    - Titular inactivo.
 *    - Sin foto o foto no CONFIRMADA (requiere atención presencial).
 *    - Colecturía/Biblioteca no disponible o con deuda (RN-08).
 *    - Ya tiene carné EMITIDO (si el trámite es EMISION).
 * 3. Emitir carné: POST /carnes con idempotency_key (AJ-19) → CarnéCard
 *    con el documento real (QR + código generados por el backend).
 * 4. Imprimir: window.print() usa la hoja CR80 del CarneCard.
 *
 * Vista previa: CarneCard con datos "PENDIENTE" antes de emitir (el QR y
 * código definitivos solo existen tras la emisión).
 */
import { useState } from 'react'
import { api } from '../../api'
import CarneCard from '../../components/carne/CarneCard.jsx'
import FotoImg from '../../components/ui/FotoImg.jsx'
import { EmptyState, InlineNotice, LoadingBlock, StatusBadge } from '../../components/ui/Feedback.jsx'
import { PanelHeader, ProcessSteps } from '../../components/ui/Panel.jsx'
import { nuevaIdemKey } from '../../lib/utils'
import { mensajeError } from '../../i18n/errores'
import SelectorTitular from './SelectorTitular.jsx'
import PanelSolvencias from './PanelSolvencias.jsx'

export default function GenerarCarne() {
  const [eleg, setEleg] = useState(null)       // elegibilidad del titular
  const [emitido, setEmitido] = useState(null) // carné recién emitido
  const [msg, setMsg] = useState(null)         // {type, text}
  const [idem, setIdem] = useState(nuevaIdemKey) // idempotency_key
  const [buscando, setBuscando] = useState(false)
  const [emitiendo, setEmitiendo] = useState(false)

  /**
   * Consulta la elegibilidad del titular elegido.
   * @param {object} t - titular del SelectorTitular.
   */
  const elegir = async (t) => {
    setEmitido(null)
    setMsg(null)
    setBuscando(true)
    try {
      setEleg(await api.elegibilidad(t.id))
    } catch (e) {
      setEleg(null)
      setMsg({ type: 'danger', text: mensajeError(e) })
    } finally { setBuscando(false) }
  }

  /**
   * Confirma presencialmente la foto CARGADA del titular y recarga la
   * elegibilidad (la foto pasa a CONFIRMADA → habilita la emisión).
   */
  const confirmarFoto = async (fid) => {
    try {
      await api.confirmarFoto(fid, true)
      setEleg(await api.elegibilidad(eleg.titular.id))
      setMsg({ type: 'success', text: 'Fotografía confirmada presencialmente.' })
    } catch (e) { setMsg({ type: 'danger', text: mensajeError(e) }) }
  }

  /**
   * Emite el carné (POST /carnes) con idempotency_key; usa la foto
   * CONFIRMADA y el tipo de trámite que decidió el backend (EMISION o
   * RENOVACION según derecho_carne). Luego recarga elegibilidad y rota
   * la idempotency_key para el próximo intento.
   */
  const emitir = async () => {
    setEmitiendo(true)
    setMsg(null)
    try {
      const c = await api.emitirCarne({
        titular_id: eleg.titular.id,
        fotografia_id: eleg.foto.id,
        tipo_tramite: eleg.derecho_carne.tramite,
        idempotency_key: idem,
      })
      setEmitido(c)
      setIdem(nuevaIdemKey())
      setEleg(await api.elegibilidad(eleg.titular.id))
      setMsg({ type: 'success', text: `Carné ${c.codigo} emitido correctamente.` })
    } catch (e) {
      setMsg({ type: 'danger', text: mensajeError(e) })
    } finally { setEmitiendo(false) }
  }

  // Bloqueos calculados en cliente a partir de la elegibilidad (espejo de
  // las reglas del backend — el servidor las vuelve a validar al emitir).
  const bloqueos = []
  if (eleg) {
    const { titular, foto, solvencia, multas, carne } = eleg
    if (titular.estado !== 'ACTIVO') bloqueos.push('El titular está inactivo')
    if (!foto) bloqueos.push('El titular no tiene fotografía')
    else if (foto.estado !== 'CONFIRMADA') bloqueos.push('La fotografía no está confirmada. Requiere atención presencial')
    // RN-08: sistema externo caído → no se presume solvencia → bloqueo.
    if (!solvencia?.disponible) bloqueos.push('Colecturía no responde. No se presume solvencia')
    else if (!solvencia.solvente) bloqueos.push('Deuda pendiente en Colecturía')
    if (!multas?.disponible) bloqueos.push('Biblioteca no responde. No se presume solvencia')
    else if (!multas.solvente) bloqueos.push('Multas pendientes en Biblioteca')
    if (eleg.derecho_carne.tramite === 'EMISION' && carne?.estado === 'EMITIDO')
      bloqueos.push('El titular ya tiene un carné emitido')
  }

  const pasoActual = emitido ? 3 : eleg ? bloqueos.length ? 1 : 2 : buscando ? 1 : 0
  // Vista previa: objeto carné "PENDIENTE" con los datos conocidos (sin QR
  // ni código real — esos se generan al emitir).
  const previsualizacion = eleg?.foto ? {
    codigo: 'PENDIENTE',
    titular: eleg.titular.nombre_completo,
    identificador: eleg.titular.identificador,
    fotografia_id: eleg.foto.id,
    tipo_tramite: eleg.derecho_carne.tramite,
    estado: 'PENDIENTE',
    fecha_vencimiento: 'Se calcula al emitir',
    monto_derecho: eleg.derecho_carne.monto,
    datos_qr: null,
  } : null

  return (
    <section className="panel-section">
      <PanelHeader
        title="Generar carné"
        description="Busque al titular presente, valide requisitos y emita el documento sin cambiar de pantalla."
      />
      <div className="panel-body">
        <ProcessSteps steps={['Buscar titular', 'Verificar requisitos', 'Emitir carné', 'Imprimir']} current={pasoActual} />
        {!eleg && !emitido && !buscando && (
          <>
            <p className="small text-muted">El sistema valida solvencias, estado del titular y fotografía antes de habilitar la emisión.</p>
            <SelectorTitular onElegir={elegir} />
          </>
        )}
        {buscando && <LoadingBlock label="Verificando elegibilidad del titular" lines={4} />}
        <InlineNotice type={msg?.type}>{msg?.text}</InlineNotice>

        {/* Panel de elegibilidad: titular + foto + solvencias + vista previa. */}
        {eleg && !emitido && (
          <div className="row g-4">
            <div className="col-lg-5">
              <h2 className="h6">Titular</h2>
              <div className="mb-3">
                <div className="fw-semibold">{eleg.titular.nombre_completo}</div>
                <div className="small text-muted">
                  <code>{eleg.titular.identificador}</code>, {eleg.titular.tipo} <StatusBadge value={eleg.titular.estado} />
                </div>
                <div className="small text-muted mt-1">
                  {eleg.titular.facultad_codigo}{eleg.titular.escuela_codigo ? ` / ${eleg.titular.escuela_codigo}` : ''}
                  {eleg.titular.carrera_codigo ? ` / ${eleg.titular.carrera_codigo}` : ''}
                </div>
                {eleg.datos_academicos && (
                  <div className="small text-muted mt-1">
                    Calidad: {eleg.datos_academicos.calidad}
                    {eleg.datos_academicos.cum != null && `, CUM ${eleg.datos_academicos.cum}`}
                    {eleg.datos_academicos.carrera_finalizada != null &&
                      `, carrera ${eleg.datos_academicos.carrera_finalizada ? 'finalizada' : 'en curso'}`}
                  </div>
                )}
              </div>

              <h2 className="h6">Fotografía</h2>
              {eleg.foto ? (
                <div className="d-flex gap-3 align-items-start flex-wrap">
                  <FotoImg fid={eleg.foto.id} alt="Fotografía del titular" />
                  <div className="small">
                    <StatusBadge value={eleg.foto.estado} />
                    {/* Confirmación presencial desde la misma pantalla de emisión. */}
                    {eleg.foto.estado === 'CARGADA' && (
                      <div className="mt-2">
                        <button type="button" className="btn btn-success btn-sm" onClick={() => confirmarFoto(eleg.foto.id)}>
                          Confirmar presencialmente
                        </button>
                      </div>
                    )}
                  </div>
                </div>
              ) : <InlineNotice type="warning">Sin fotografía registrada.</InlineNotice>}
              {eleg.carne && (
                <p className="small text-muted mt-3 mb-0">
                  Carné actual: <code>{eleg.carne.codigo}</code>, {eleg.carne.estado}
                  {eleg.carne.fecha_vencimiento && `, vence ${eleg.carne.fecha_vencimiento}`}
                </p>
              )}
            </div>

            <div className="col-lg-7">
              <h2 className="h6">Solvencias y requisitos</h2>
              <div className="table-responsive">
                <PanelSolvencias solvencia={eleg.solvencia} multas={eleg.multas} />
              </div>
              <p className="small mt-3 mb-2">
                Trámite: <strong>{eleg.derecho_carne.tramite === 'EMISION' ? 'Primera emisión' : 'Renovación'}</strong>,
                derecho: <strong>${eleg.derecho_carne.monto.toFixed(2)}</strong>
              </p>
              {!!bloqueos.length && (
                <InlineNotice type="warning">
                  <div>
                    <strong>No se puede generar el carné:</strong>
                    <ul className="mb-0 mt-1">{bloqueos.map((b) => <li key={b}>{b}</li>)}</ul>
                  </div>
                </InlineNotice>
              )}

              <h2 className="h6 mt-4">Vista previa del carné</h2>
              {previsualizacion ? (
                <div>
                  <CarneCard carne={previsualizacion} />
                  <p className="small text-muted mt-2">Vista previa informativa. El código y el QR definitivos se generan al emitir.</p>
                </div>
              ) : (
                <EmptyState title="Vista previa no disponible">El titular necesita una fotografía para componer la vista previa.</EmptyState>
              )}

              <div className="d-flex gap-2 flex-wrap mt-3">
                <button type="button" className="btn btn-primary" disabled={!!bloqueos.length || emitiendo} onClick={emitir}>
                  {emitiendo ? 'Emitiendo carné...' : 'Generar carné'}
                </button>
                <button type="button" className="btn btn-outline-secondary"
                        onClick={() => { setEleg(null); setEmitido(null); setMsg(null) }}>
                  Otro titular
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Carné emitido: documento real + imprimir + nuevo trámite. */}
        {emitido && (
          <div className="mt-3">
            <InlineNotice type="success">Carné <code>{emitido.codigo}</code> emitido correctamente.</InlineNotice>
            <div className="d-flex gap-3 align-items-start flex-wrap">
              <CarneCard carne={emitido} />
              <div className="d-flex flex-column gap-2">
                <button type="button" className="btn btn-primary" onClick={() => window.print()}>
                  Imprimir carné
                </button>
                <button type="button" className="btn btn-outline-secondary"
                        onClick={() => { setEmitido(null); setEleg(null); setMsg(null) }}>Nuevo trámite</button>
              </div>
            </div>
          </div>
        )}
      </div>
    </section>
  )
}
