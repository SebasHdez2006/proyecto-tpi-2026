import { useEffect, useState } from 'react'
import { api } from '../../api'
import { EmptyState, InlineNotice, LoadingBlock } from '../../components/ui/Feedback.jsx'
import { PanelHeader } from '../../components/ui/Panel.jsx'

export default function Carta({ sesion }) {
  const [carta, setCarta] = useState(undefined)
  const [err, setErr] = useState('')
  useEffect(() => {
    if (!sesion.titular_id) { setCarta(null); return }
    api.cartaDeTitular(sesion.titular_id).then(setCarta).catch((e) => {
      if (e.status === 404) setCarta(null); else setErr(e.message)
    })
  }, [sesion.titular_id])
  if (err) return <InlineNotice type="danger">{err}</InlineNotice>
  if (carta === undefined) return <LoadingBlock label="Consultando carta" lines={2} />
  return (
    <section className="panel-section">
      <PanelHeader title="Carta de egresado" description="Documento de egresado emitido por la unidad." />
      <div className="panel-body">
        {carta ? (
          <div className="d-flex gap-3 align-items-start flex-wrap">
            <div>
              <p className="mb-1">Número: <code>{carta.numero}</code></p>
              <p className="small text-muted mb-1">
                Calidad al emitir: {carta.calidad_al_emitir} · CUM: {carta.cum_al_emitir} ·
                emitida {carta.fecha_emision?.slice(0, 10)}
              </p>
              <a className="btn btn-primary btn-sm" target="_blank" rel="noreferrer"
                 href={api.cartaDocumento(carta.numero)}>Ver documento</a>
            </div>
          </div>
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
