/**
 * Vista "Gestionar fotografías" (staff) — cola de revisión presencial.
 *
 * Lista las fotos en estado CARGADA (subidas por titulares, pendientes de
 * confirmación presencial — ERR_FOTO_SIN_CONFIRMAR si se usan sin ella).
 * El staff puede:
 * - Confirmar individualmente o por lote (selección múltiple).
 * - Eliminar fotos NO vinculadas a un carné emitido (ERR_FOTO_VINCULADA).
 * - Abrir el "modo revisión": visor grande con atajos de teclado
 *   (A=confirmar, Q/Supr=eliminar, ←/→=navegar, Esc=cerrar) para procesar
 *   la cola rápido durante la atención presencial.
 *
 * Paginación cliente de 12 por página. "Actualizar" recarga la cola.
 */
import { useCallback, useEffect, useState } from 'react'
import { api } from '../../api'
import FotoImg from '../../components/ui/FotoImg.jsx'
import { EmptyState, InlineNotice, LoadingBlock, StatusBadge } from '../../components/ui/Feedback.jsx'
import { PanelHeader, PaginationControls } from '../../components/ui/Panel.jsx'
import { fmtFechaHora } from '../../lib/formatos'
import { mensajeError } from '../../i18n/errores'

export default function GestionarFotos() {
  const [items, setItems] = useState(undefined)  // undefined=cargando
  const [msg, setMsg] = useState(null)           // {type, text}
  const [seleccionadas, setSeleccionadas] = useState(new Set()) // ids marcados
  const [procesando, setProcesando] = useState(false)
  const [pagina, setPagina] = useState(0)
  const [revisionId, setRevisionId] = useState(null) // foto en modo revisión

  /** Recarga la cola de pendientes y limpia la selección. */
  const cargar = useCallback(() => {
    setItems(undefined)
    setSeleccionadas(new Set())
    api.fotosPendientes().then((d) => setItems(d.items)).catch((e) => {
      setItems([])
      setMsg({ type: 'danger', text: mensajeError(e) })
    })
  }, [])
  useEffect(cargar, [cargar])

  /** Confirma una foto individualmente (POST /fotos/{id}/confirmar). */
  const confirmar = async (fid) => {
    setProcesando(true)
    try {
      await api.confirmarFoto(fid, true)
      setMsg({ type: 'success', text: 'Fotografía confirmada.' })
      cargar()
    } catch (e) { setMsg({ type: 'danger', text: mensajeError(e) }) }
    finally { setProcesando(false) }
  }
  /** Elimina una foto (DELETE /fotos/{id}); el backend rechaza si está vinculada. */
  const quitar = async (fid) => {
    setProcesando(true)
    try {
      await api.eliminarFoto(fid)
      setMsg({ type: 'success', text: 'Fotografía eliminada.' })
      cargar()
    } catch (e) { setMsg({ type: 'danger', text: mensajeError(e) }) }
    finally { setProcesando(false) }
  }

  /** Alterna un id en el Set de selección (inmutable). */
  const alternar = (fid) => {
    const next = new Set(seleccionadas)
    if (next.has(fid)) next.delete(fid)
    else next.add(fid)
    setSeleccionadas(next)
  }

  const lista = items || []
  const porPagina = 12
  const totalPaginas = Math.max(1, Math.ceil(lista.length / porPagina))
  const paginaActual = Math.min(pagina, totalPaginas - 1)
  const listaPagina = lista.slice(paginaActual * porPagina, (paginaActual + 1) * porPagina)

  /** Marca/desmarca todas las fotos de la página actual. */
  const alternarTodas = () => {
    const idsPagina = listaPagina.map((f) => f.id)
    const todas = idsPagina.length && idsPagina.every((id) => seleccionadas.has(id))
    const next = new Set(seleccionadas)
    if (todas) idsPagina.forEach((id) => next.delete(id))
    else idsPagina.forEach((id) => next.add(id))
    setSeleccionadas(next)
  }

  /**
   * Confirma todas las fotos seleccionadas en lote (secuencial — la API no
   * tiene endpoint de lote). Acumula éxitos y errores por foto.
   */
  const confirmarLote = async () => {
    if (!seleccionadas.size) return
    setProcesando(true)
    setMsg(null)
    let ok = 0
    const errores = []
    for (const fid of seleccionadas) {
      try {
        await api.confirmarFoto(fid, true)
        ok += 1
      } catch (e) { errores.push(`#${fid}: ${mensajeError(e)}`) }
    }
    setProcesando(false)
    if (errores.length) setMsg({ type: 'danger', text: `${ok} confirmada(s). Errores: ${errores.join(' | ')}` })
    else setMsg({ type: 'success', text: `${ok} fotografía(s) confirmada(s).` })
    cargar()
  }

  // ---------- Modo revisión ----------
  // La foto abierta en el visor grande (null = modo lista).
  const revision = revisionId != null ? lista.find((f) => f.id === revisionId) : null
  const idxRevision = revision ? listaPagina.findIndex((f) => f.id === revision.id) : -1
  /** Navega a la foto siguiente/anterior dentro de la página. */
  const navegar = (delta) => {
    const next = listaPagina[idxRevision + delta]
    if (next) setRevisionId(next.id)
  }
  // Tras confirmar/quitar en revisión: avanza a la siguiente de la página
  // o cierra si no queda ninguna.
  const accionEnRevision = async (fn, fid) => {
    const siguiente = listaPagina[idxRevision + 1]
    await fn(fid)
    setRevisionId(siguiente ? siguiente.id : null)
  }

  // Atajos de teclado del modo revisión (ignorados dentro de inputs).
  useEffect(() => {
    if (revisionId == null) return undefined
    const onKey = (e) => {
      if (e.target.matches('input, textarea, select, [contenteditable]')) return
      const k = e.key.toLowerCase()
      if (k === 'escape') { e.preventDefault(); setRevisionId(null); return }
      if (procesando) return
      if (k === 'a') { e.preventDefault(); accionEnRevision(confirmar, revision.id) }
      else if (k === 'q' || e.key === 'Delete') {
        e.preventDefault()
        if (window.confirm('¿Eliminar esta fotografía? No se puede deshacer.')) accionEnRevision(quitar, revision.id)
      } else if (e.key === 'ArrowRight') { e.preventDefault(); navegar(1) }
      else if (e.key === 'ArrowLeft') { e.preventDefault(); navegar(-1) }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [revisionId, procesando, listaPagina])

  const enRevision = revisionId != null

  return (
    <section className="panel-section">
      <PanelHeader
        title="Gestionar fotografías"
        description="Cola de fotografías cargadas que requieren confirmación presencial."
        actions={
          <>
            {lista.length > 0 && <span className="small text-muted me-2">Quedan {lista.length}</span>}
            <button type="button" className="btn btn-outline-primary btn-sm" onClick={cargar} disabled={items === undefined || procesando}>Actualizar</button>
          </>
        }
      />
      <div className="panel-body">
        <InlineNotice type={msg?.type}>{msg?.text}</InlineNotice>

        {/* Modo revisión: foto grande + metadatos + acciones con atajos. */}
        {enRevision && (
          revision ? (
            <div className="foto-review mb-4">
              <div>
                <FotoImg fid={revision.id} alt={`Fotografía ${revision.id} de ${revision.titular}`} className="foto-review-img" style={{ aspectRatio: '3 / 4' }} />
              </div>
              <div>
                <h2 className="h6">{revision.titular} <code className="small">{revision.identificador}</code></h2>
                <div className="foto-review-meta">
                  <div>Estado: <StatusBadge value={revision.estado} /></div>
                  <div>Formato: {revision.formato} · {(revision.tamano_bytes / 1024).toFixed(0)} KB · origen {revision.origen}</div>
                  <div>Recibida: {fmtFechaHora(revision.creado_en)}</div>
                  {revision.vinculada_a_carne && <div className="mt-1"><StatusBadge value="Vinculada a carné" tone="warning" /></div>}
                </div>
                <div className="d-flex gap-2 flex-wrap mt-3">
                  <button type="button" className="btn btn-success" disabled={procesando}
                          onClick={() => accionEnRevision(confirmar, revision.id)}>
                    Confirmar <kbd>A</kbd>
                  </button>
                  <button type="button" className="btn btn-outline-danger" disabled={procesando}
                          onClick={() => window.confirm('¿Eliminar esta fotografía? No se puede deshacer.') && accionEnRevision(quitar, revision.id)}>
                    Eliminar <kbd>Q</kbd>
                  </button>
                  <button type="button" className="btn btn-outline-secondary" onClick={() => navegar(-1)} disabled={idxRevision <= 0}>
                    ← Anterior
                  </button>
                  <button type="button" className="btn btn-outline-secondary" onClick={() => navegar(1)} disabled={idxRevision < 0 || idxRevision >= listaPagina.length - 1}>
                    Siguiente →
                  </button>
                  <button type="button" className="btn btn-outline-secondary" onClick={() => setRevisionId(null)}>
                    Cerrar <kbd>Esc</kbd>
                  </button>
                </div>
                <p className="foto-review-atajos">
                  Atajos: <kbd>A</kbd> confirmar · <kbd>Q</kbd>/<kbd>Supr</kbd> eliminar · <kbd>←</kbd>/<kbd>→</kbd> navegar · <kbd>Esc</kbd> cerrar
                </p>
              </div>
            </div>
          ) : (
            <LoadingBlock label="Cargando fotografía" lines={2} />
          )
        )}

        {/* Modo lista: selección múltiple + tabla paginada. */}
        {items === undefined && !enRevision ? <LoadingBlock label="Cargando cola de fotografías" lines={4} /> : (
          !enRevision && (
          <>
            {!!lista.length && (
              <div className="batch-bar">
                <label className="d-flex align-items-center gap-2 mb-0">
                  <input type="checkbox" className="form-check-input mt-0" checked={!!listaPagina.length && listaPagina.every((f) => seleccionadas.has(f.id))}
                         onChange={alternarTodas} aria-label="Seleccionar todas las fotografías" />
                  <span>{seleccionadas.size} seleccionada(s)</span>
                </label>
                <button type="button" className="btn btn-success btn-sm" disabled={!seleccionadas.size || procesando} onClick={confirmarLote}>
                  {procesando ? 'Procesando…' : 'Confirmar seleccionadas'}
                </button>
              </div>
            )}
            {!!lista.length && (
              <div className="table-responsive mt-3">
                <table className="table table-sm align-middle table-mobile-stack">
                  <thead><tr><th>Sel.</th><th>Foto</th><th>Titular</th><th className="d-none d-lg-table-cell">Detalles</th><th>Estado</th><th className="d-none d-md-table-cell">Recibida</th><th>Acciones</th></tr></thead>
                  <tbody>
                    {listaPagina.map((f) => (
                      <tr key={f.id}>
                        <td>
                          <input type="checkbox" className="form-check-input" checked={seleccionadas.has(f.id)} onChange={() => alternar(f.id)}
                                 aria-label={`Seleccionar fotografía ${f.id}`} />
                        </td>
                        <td data-label="Foto"><FotoImg fid={f.id} alt={`Fotografía ${f.id}`} /></td>
                        <td data-label="Titular"><code>{f.identificador}</code><div className="small text-muted">{f.titular}</div></td>
                        <td className="small d-none d-lg-table-cell">
                          {f.formato}, {(f.tamano_bytes / 1024).toFixed(0)} KB, {f.origen}
                          {f.vinculada_a_carne && <div className="mt-1"><StatusBadge value="Vinculada a carné" tone="warning" /></div>}
                        </td>
                        <td data-label="Estado"><StatusBadge value={f.estado} /></td>
                        <td className="small text-muted d-none d-md-table-cell" data-label="Recibida">{f.creado_en?.slice(0, 16).replace('T', ' ')}</td>
                        <td className="text-nowrap actions-cell">
                          <button type="button" className="btn btn-outline-primary btn-sm me-1" onClick={() => setRevisionId(f.id)}>Revisar</button>
                          <button type="button" className="btn btn-success btn-sm me-1" disabled={procesando} onClick={() => confirmar(f.id)}>Confirmar</button>
                          {/* Eliminar solo si NO está vinculada a un carné emitido. */}
                          {!f.vinculada_a_carne &&
                            <button type="button" className="btn btn-outline-danger btn-sm" disabled={procesando} onClick={() => window.confirm('¿Eliminar esta fotografía? No se puede deshacer.') && quitar(f.id)}>Eliminar</button>}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                <PaginationControls pagina={paginaActual} total={lista.length} porPagina={porPagina} onChange={setPagina} />
              </div>
            )}
            {!lista.length && (
              <EmptyState title="No hay fotografías pendientes">
                Cuando un titular cargue una fotografía aparecerá aquí para revisión presencial.
              </EmptyState>
            )}
          </>
          )
        )}
      </div>
    </section>
  )
}
