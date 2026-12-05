import { Fragment, useEffect, useState } from 'react'
import { api } from '../../api'
import { EmptyState, InlineNotice, LoadingBlock, StatusBadge } from '../../components/ui/Feedback.jsx'
import { PanelHeader } from '../../components/ui/Panel.jsx'
import { fmtFechaHora } from '../../lib/formatos'
import { mensajeError } from '../../i18n/errores'

const EVENTOS_BITACORA = ['SESION_INICIADA', 'SESION_CREADA', 'CARNE_EMITIDO', 'CARTA_EMITIDA',
  'FOTO_CARGADA', 'FOTO_CONFIRMADA', 'TITULAR_CREADO', 'TITULAR_EDITADO', 'TITULAR_INACTIVADO',
  'CITA_RESERVADA', 'CITA_CANCELADA', 'DATOS_ACADEMICOS_EDITADOS',
  'CONTACTO_EDITADO']
const ENTIDADES_BITACORA = ['titulares', 'carnes', 'cartas', 'fotografias', 'citas', 'sesiones', 'cuentas']

function Copiable({ texto }) {
  const [copiado, setCopiado] = useState(false)
  return (
    <button type="button" className="copy-btn" title="Copiar"
      onClick={async () => {
        try { await navigator.clipboard.writeText(texto); setCopiado(true); setTimeout(() => setCopiado(false), 1500) }
        catch { /* portapapeles no disponible */ }
      }}>
      {copiado ? 'Copiado' : 'Copiar'}
    </button>
  )
}

function exportarCsv(items) {
  const cols = ['id', 'creado_en', 'evento', 'resultado', 'entidad', 'entidad_id', 'actor', 'request_id']
  const filas = items.map((b) => [
    b.id, b.creado_en, b.evento, b.resultado, b.entidad, b.entidad_id,
    b.actor_cuenta_id ? `cuenta #${b.actor_cuenta_id}` : b.actor_servicio_id ? `servicio #${b.actor_servicio_id}` : b.actor_sistema || 'sistema',
    b.request_id,
  ])
  const csv = [cols.join(','), ...filas.map((f) => f.map((v) => `"${String(v ?? '').replace(/"/g, '""')}"`).join(','))].join('\n')
  const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }))
  const a = document.createElement('a')
  a.href = url; a.download = `bitacora-${new Date().toISOString().slice(0, 10)}.csv`
  a.click(); URL.revokeObjectURL(url)
}

export default function Bitacora() {
  const [bit, setBit] = useState(undefined)
  const [evento, setEvento] = useState('')
  const [entidad, setEntidad] = useState('')
  const [desde, setDesde] = useState('')
  const [hasta, setHasta] = useState('')
  const [pagina, setPagina] = useState(1)
  const [total, setTotal] = useState(0)
  const [error, setError] = useState('')
  const [abierta, setAbierta] = useState(null)
  useEffect(() => {
    setBit(undefined)
    setError('')
    setAbierta(null)
    api.bitacora({
      tamano: 50, pagina,
      evento: evento || undefined,
      entidad: entidad || undefined,
      desde: desde ? `${desde}T00:00:00` : undefined,
      hasta: hasta ? `${hasta}T23:59:59` : undefined,
    })
      .then((d) => { setBit(d.items); setTotal(d.total) })
      .catch((e) => { setBit([]); setError(mensajeError(e)) })
  }, [evento, entidad, desde, hasta, pagina])
  const tonoEvento = (ev) => ev?.includes('ERROR') || ev?.includes('FALL') ? 'danger'
    : ev?.includes('EMIT') || ev?.includes('CREAD') || ev?.includes('CONFIRM') ? 'success'
    : 'info'
  const actorTxt = (b) => b.actor_cuenta_id ? `cuenta #${b.actor_cuenta_id}`
    : b.actor_servicio_id ? `servicio #${b.actor_servicio_id}`
    : b.actor_sistema || 'sistema'
  const hayFiltros = evento || entidad || desde || hasta
  return (
    <section className="panel-section">
      <PanelHeader
        title="Bitácora de auditoría"
        description="Eventos administrativos y operativos registrados por el sistema."
        actions={
          <div className="d-flex gap-2 align-items-end">
            {!!bit?.length && (
              <button type="button" className="btn btn-outline-secondary btn-sm" onClick={() => exportarCsv(bit)}>
                Exportar CSV
              </button>
            )}
          </div>
        }
      />
      <div className="panel-body">
        <div className="bitacora-filtros">
          <div className="campo">
            <label className="form-label small mb-1" htmlFor="filtro-evento-bitacora">Evento</label>
            <select id="filtro-evento-bitacora" className="form-select form-select-sm"
                    value={evento} onChange={(e) => { setEvento(e.target.value); setPagina(1) }}>
              <option value="">Todos los eventos</option>
              {EVENTOS_BITACORA.map((ev) => <option key={ev} value={ev}>{ev}</option>)}
            </select>
          </div>
          <div className="campo">
            <label className="form-label small mb-1" htmlFor="filtro-entidad-bitacora">Entidad</label>
            <select id="filtro-entidad-bitacora" className="form-select form-select-sm"
                    value={entidad} onChange={(e) => { setEntidad(e.target.value); setPagina(1) }}>
              <option value="">Todas las entidades</option>
              {ENTIDADES_BITACORA.map((en) => <option key={en} value={en}>{en}</option>)}
            </select>
          </div>
          <div className="campo">
            <label className="form-label small mb-1" htmlFor="filtro-desde-bitacora">Desde</label>
            <input id="filtro-desde-bitacora" type="date" className="form-control form-control-sm"
                   value={desde} onChange={(e) => { setDesde(e.target.value); setPagina(1) }} />
          </div>
          <div className="campo">
            <label className="form-label small mb-1" htmlFor="filtro-hasta-bitacora">Hasta</label>
            <input id="filtro-hasta-bitacora" type="date" className="form-control form-control-sm"
                   value={hasta} onChange={(e) => { setHasta(e.target.value); setPagina(1) }} />
          </div>
          {hayFiltros && (
            <button type="button" className="btn btn-outline-secondary btn-sm"
                    onClick={() => { setEvento(''); setEntidad(''); setDesde(''); setHasta(''); setPagina(1) }}>
              Limpiar
            </button>
          )}
        </div>
        <div className="d-flex justify-content-between align-items-center gap-2 flex-wrap mb-3">
          <p className="small text-muted mb-0">{total.toLocaleString('es')} eventos registrados</p>
          {hayFiltros && <StatusBadge value="Filtro activo" tone="info" />}
        </div>
        <InlineNotice type="danger">{error}</InlineNotice>
        {bit === undefined ? <LoadingBlock label="Cargando bitácora" lines={5} /> : (
          <>
            {!!bit.length && (
              <div className="table-responsive">
                <table className="table table-sm align-middle">
                  <thead><tr><th>Evento</th><th>Resultado</th><th>Entidad</th><th>Actor</th><th>Fecha</th><th>Request</th><th /></tr></thead>
                  <tbody>
                    {bit.map((b) => (
                      <Fragment key={b.id}>
                        <tr className="bitacora-row" onClick={() => setAbierta(abierta === b.id ? null : b.id)}
                            aria-expanded={abierta === b.id}>
                          <td><StatusBadge value={b.evento} tone={tonoEvento(b.evento)} /></td>
                          <td>{b.resultado}</td>
                          <td>{b.entidad} {b.entidad_id}</td>
                          <td>{actorTxt(b)}</td>
                          <td className="small text-muted">{fmtFechaHora(b.creado_en)}</td>
                          <td>
                            <code>{b.request_id?.slice(0, 8)}</code>{' '}
                            {b.request_id && <Copiable texto={b.request_id} />}
                          </td>
                          <td className="text-muted small">{abierta === b.id ? '▾' : '▸'}</td>
                        </tr>
                        {abierta === b.id && (
                          <tr>
                            <td colSpan="7">
                              <div className="bitacora-detalle">
                                {b.detalle ? <pre>{JSON.stringify(b.detalle, null, 2)}</pre> : <span>Sin detalle adicional.</span>}
                                {b.ip_origen && <div className="mt-1">IP: {b.ip_origen}</div>}
                                {b.request_id && <div className="mt-1">request_id: <code>{b.request_id}</code></div>}
                              </div>
                            </td>
                          </tr>
                        )}
                      </Fragment>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            {!bit.length && <EmptyState title="Sin eventos">No hay registros para el filtro seleccionado.</EmptyState>}
            {total > 50 && (
              <div className="d-flex justify-content-center gap-2 mt-3">
                <button type="button" className="btn btn-outline-secondary btn-sm" disabled={pagina <= 1}
                        onClick={() => setPagina((p) => p - 1)}>Anterior</button>
                <span className="small text-muted align-self-center">Página {pagina}</span>
                <button type="button" className="btn btn-outline-secondary btn-sm" disabled={pagina * 50 >= total}
                        onClick={() => setPagina((p) => p + 1)}>Siguiente</button>
              </div>
            )}
          </>
        )}
      </div>
    </section>
  )
}
