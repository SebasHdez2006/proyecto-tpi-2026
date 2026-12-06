/**
 * Vista "Carta de egresado" (estudiante).
 *
 * Consulta la carta emitida del titular (GET /titulares/{id}/carta) y el
 * expediente para los datos de la hoja. Tres estados:
 * - cargando (carta === undefined) → skeleton.
 * - emitida → CartaHoja + botones "Ver documento" (PDF en pestaña nueva)
 *   e "Imprimir carta" (window.print, la hoja tiene estilos @media print).
 * - sin carta (404 → carta === null) → EmptyState explicando los requisitos
 *   (egresado, carrera finalizada, CUM ≥ 7.0; la emite el Encargado).
 */
import { useEffect, useState } from 'react'
import { api } from '../../api'
import CartaHoja from '../../components/carta/CartaHoja.jsx'
import { EmptyState, InlineNotice, LoadingBlock } from '../../components/ui/Feedback.jsx'
import { PanelHeader } from '../../components/ui/Panel.jsx'
import { mensajeError } from '../../i18n/errores'

/**
 * @param {object} sesion - sesión actual; usa sesion.titular_id.
 */
export default function Carta({ sesion }) {
  // undefined = cargando · null = no tiene carta · object = carta emitida.
  const [carta, setCarta] = useState(undefined)
  const [exp, setExp] = useState(null)   // expediente (nombre, identificador)
  const [err, setErr] = useState('')

  useEffect(() => {
    // Sin titular asociado no hay carta que consultar.
    if (!sesion.titular_id) { setCarta(null); return }
    api.cartaDeTitular(sesion.titular_id).then(setCarta).catch((e) => {
      // 404 = simplemente no emitida (no es error de UI); otro error sí.
      if (e.status === 404) setCarta(null); else setErr(mensajeError(e))
    })
    // El expediente da nombre e identificador para la hoja (falla silenciosa:
    // la carta ya los trae parcialmente, no es crítico).
    api.miExpediente().then(setExp).catch(() => {})
  }, [sesion.titular_id])

  if (err) return <InlineNotice type="danger">{err}</InlineNotice>
  if (carta === undefined) return <LoadingBlock label="Consultando carta" lines={3} />
  return (
    <section className="panel-section">
      <PanelHeader
        title="Carta de egresado"
        description="Documento de egresado emitido por la unidad."
      />
      <div className="panel-body">
        {carta ? (
          <>
            {/* La hoja usa calidad/CUM "al emitir" (snapshot histórico), no los
                actuales del expediente — la carta certifica ese momento. */}
            <CartaHoja
              nombre={exp?.nombre_completo}
              identificador={exp?.identificador}
              calidad={carta.calidad_al_emitir}
              cum={carta.cum_al_emitir}
              numero={carta.numero}
              fechaEmision={carta.fecha_emision}
            />
            <div className="d-flex gap-2 flex-wrap justify-content-center mt-3 no-print">
              {/* Documento PDF oficial generado por el backend. */}
              <a className="btn btn-outline-secondary btn-sm" target="_blank" rel="noreferrer"
                 href={api.cartaDocumento(carta.numero)}>Ver documento</a>
              {/* Imprime solo la hoja (@media print oculta el resto de la app). */}
              <button type="button" className="btn btn-primary btn-sm" onClick={() => window.print()}>
                Imprimir carta
              </button>
            </div>
          </>
        ) : (
          <EmptyState title="Sin carta de egresado">
            <>
              Solo para egresados con carrera finalizada y CUM ≥ 7.0. La emisión la realiza
              el Encargado tras verificar solvencias en la unidad.
              {!sesion.titular_id && <p className="small text-muted mb-0 mt-2">La cuenta no tiene titular asociado.</p>}
            </>
          </EmptyState>
        )}
      </div>
    </section>
  )
}
