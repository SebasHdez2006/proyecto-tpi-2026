import { useEffect, useState } from 'react'
import { api } from '../../api'
import CartaHoja from '../../components/carta/CartaHoja.jsx'
import { EmptyState, InlineNotice, LoadingBlock } from '../../components/ui/Feedback.jsx'
import { PanelHeader } from '../../components/ui/Panel.jsx'
import { mensajeError } from '../../i18n/errores'

export default function Carta({ sesion }) {
  const [carta, setCarta] = useState(undefined)
  const [exp, setExp] = useState(null)
  const [err, setErr] = useState('')
  useEffect(() => {
    if (!sesion.titular_id) { setCarta(null); return }
    api.cartaDeTitular(sesion.titular_id).then(setCarta).catch((e) => {
      if (e.status === 404) setCarta(null); else setErr(mensajeError(e))
    })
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
            <CartaHoja
              nombre={exp?.nombre_completo}
              identificador={exp?.identificador}
              calidad={carta.calidad_al_emitir}
              cum={carta.cum_al_emitir}
              numero={carta.numero}
              fechaEmision={carta.fecha_emision}
            />
            <div className="d-flex gap-2 flex-wrap justify-content-center mt-3 no-print">
              <a className="btn btn-outline-secondary btn-sm" target="_blank" rel="noreferrer"
                 href={api.cartaDocumento(carta.numero)}>Ver documento</a>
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
