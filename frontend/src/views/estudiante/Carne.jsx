/**
 * Vista "Mi carné" (estudiante) — pieza central del sistema.
 *
 * Consulta el carné vigente del titular (GET /titulares/{id}/carne):
 * - cargando → skeleton.
 * - emitido → CarneCard (tarjeta 3D con frente/reverso, QR, modo mostrar,
 *   hoja de impresión CR80) + datos de emisión/vencimiento y el endpoint
 *   público de verificación.
 * - no emitido (404) → EmptyState indicando acudir a la unidad con foto
 *   confirmada.
 */
import { useEffect, useState } from 'react'
import { api } from '../../api'
import CarneCard from '../../components/carne/CarneCard.jsx'
import { EmptyState, InlineNotice, LoadingBlock, StatusBadge } from '../../components/ui/Feedback.jsx'
import { PanelHeader } from '../../components/ui/Panel.jsx'
import { mensajeError } from '../../i18n/errores'

/**
 * @param {object} sesion - sesión actual; usa sesion.titular_id.
 */
export default function Carne({ sesion }) {
  // undefined = cargando · null = sin carné · object = carné vigente.
  const [carne, setCarne] = useState(undefined)
  const [err, setErr] = useState('')

  useEffect(() => {
    if (!sesion.titular_id) {
      setCarne(null)
      return
    }
    api.carneDeTitular(sesion.titular_id).then(setCarne).catch((e) => {
      if (e.status === 404) setCarne(null)
      else setErr(mensajeError(e))
    })
  }, [sesion.titular_id])

  if (err) return <InlineNotice type="danger">{err}</InlineNotice>
  if (carne === undefined) return <LoadingBlock label="Consultando carné" lines={3} />
  if (!carne) return (
    <section className="panel-section">
      <PanelHeader title="Mi carné" description="Estado de emisión del documento institucional." />
      <div className="panel-body">
        <EmptyState title="Carné no emitido">
          {sesion.titular_id
            ? 'Acude a la unidad con tu fotografía confirmada para completar la emisión.'
            : 'La cuenta no tiene titular asociado.'}
        </EmptyState>
      </div>
    </section>
  )

  return (
    <section className="panel-section">
      <PanelHeader
        title="Mi carné"
        description="Tu documento institucional digital. Toca el carné para ver el reverso."
        actions={<StatusBadge value={carne.estado} />}
      />
      <div className="panel-body">
        <div className="d-flex gap-4 align-items-start flex-wrap justify-content-center">
          <CarneCard carne={carne} />
          <div className="d-flex flex-column gap-2" style={{ minWidth: 230 }}>
            {/* window.print() imprime la hoja CR80 oculta del CarneCard. */}
            <button type="button" className="btn btn-primary" onClick={() => window.print()}>Imprimir carné</button>
            <div className="small text-muted">
              <div>Emitido: {carne.fecha_emision?.slice(0, 10)}</div>
              <div>Vence: {carne.fecha_vencimiento}</div>
              {/* Endpoint público de verificación del QR — sin autenticación,
                  lo usa quien escanea el código del carné. */}
              <div className="mt-2">Verificación pública: <code>/api/v1/carnes/{carne.codigo}/verificacion</code></div>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}
