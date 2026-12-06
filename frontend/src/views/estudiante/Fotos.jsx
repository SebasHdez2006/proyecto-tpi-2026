/**
 * Vista "Mi fotografía" (estudiante) — carga y seguimiento de la foto.
 *
 * Flujo del proceso (ProcessSteps):
 * 1. Seleccionar archivo (input file oculto, JPG/PNG ≤ 5 MB).
 * 2. Revisar requisitos: checklist con validación local (formato, tamaño,
 *    vista previa) + guía de encuadre 3:4 para el carné.
 * 3. Cargar fotografía: POST /titulares/{id}/fotos (multipart) → estado
 *    CARGADA, pendiente de confirmación PRESENCIAL en la unidad.
 * 4. Confirmación presencial: la hace el staff en GestionarFotos — el
 *    estudiante no puede auto-confirmar.
 *
 * Historial: grid de fotos con FotoImg (descarga autenticada), estado y
 * acciones de staff si aplica. La foto activa (es_activa) es la del carné.
 *
 * La validación local es UX; el servidor repite la misma validación
 * (ERR_FOTO_FORMATO_INVALIDO si no pasa).
 */
import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '../../api'
import FotoImg from '../../components/ui/FotoImg.jsx'
import { EmptyState, InlineNotice, LoadingBlock, StatusBadge } from '../../components/ui/Feedback.jsx'
import { PanelHeader, ProcessSteps } from '../../components/ui/Panel.jsx'
import { mensajeError } from '../../i18n/errores'

export default function Fotos({ sesion }) {
  const [fotos, setFotos] = useState(undefined)   // undefined=cargando
  const [msg, setMsg] = useState(null)            // {type, text}
  const [vista, setVista] = useState(null)        // foto ampliada (id)
  const [archivo, setArchivo] = useState(null)    // File seleccionado
  const [archivoUrl, setArchivoUrl] = useState(null) // objectURL de vista previa
  const [subiendo, setSubiendo] = useState(false)
  const inputRef = useRef()
  const tid = sesion.titular_id
  // Límite del servidor: FOTO_MAX_MB (defecto 5 MB; ERR_FOTO_FORMATO_INVALIDO
  // si se excede). VITE_FOTO_MAX_MB lo hornea el build (mismo valor que el
  // backend en deploy/.env) para que la validación local no se desincronice.
  const maxMb = Number(import.meta.env.VITE_FOTO_MAX_MB) || 5
  const maxBytes = maxMb * 1024 * 1024

  /** Carga el historial de fotos del titular. */
  const cargar = useCallback(() => {
    if (!tid) return
    api.fotos(tid).then((d) => setFotos(d.items)).catch((e) => {
      setFotos([])
      setMsg({ type: 'danger', text: mensajeError(e) })
    })
  }, [tid])
  useEffect(cargar, [cargar])

  // objectURL de la vista previa del archivo local; se revoca al cambiar
  // de archivo o desmontar para no fugas memoria.
  useEffect(() => {
    if (!archivo) {
      setArchivoUrl(null)
      return undefined
    }
    const url = URL.createObjectURL(archivo)
    setArchivoUrl(url)
    return () => URL.revokeObjectURL(url)
  }, [archivo])

  // Validaciones locales (espejo de las del backend).
  const formatoValido = archivo
    ? ['image/jpeg', 'image/png'].includes(archivo.type) || /\.(jpe?g|png)$/i.test(archivo.name)
    : false
  const tamanoValido = archivo ? archivo.size <= maxBytes : false
  const puedeSubir = !!archivo && formatoValido && tamanoValido && !subiendo

  /** Registra el archivo elegido en el input (valida al subir, no aquí). */
  const seleccionar = (e) => {
    const f = e.target.files?.[0]
    setMsg(null)
    setArchivo(f || null)
  }

  /** Limpia la selección (archivo + input) tras subir o cancelar. */
  const limpiarSeleccion = () => {
    setArchivo(null)
    if (inputRef.current) inputRef.current.value = ''
  }

  /** Sube la foto: POST /titulares/{id}/fotos → queda CARGADA (revisión). */
  const subir = async () => {
    if (!archivo || !puedeSubir) return
    setSubiendo(true)
    setMsg(null)
    try {
      await api.subirFoto(tid, archivo)
      setMsg({ type: 'success', text: 'Fotografía cargada. Queda pendiente de confirmación presencial.' })
      limpiarSeleccion()
      cargar()
    } catch (e2) {
      setMsg({ type: 'danger', text: mensajeError(e2) })
    } finally {
      setSubiendo(false)
    }
  }

  /** Staff: confirma una foto CARGADA (presencial). */
  const confirmar = async (fid) => {
    try {
      await api.confirmarFoto(fid, true)
      setMsg({ type: 'success', text: 'Fotografía confirmada.' })
      cargar()
    } catch (e) { setMsg({ type: 'danger', text: mensajeError(e) }) }
  }
  /** Staff: elimina una foto. */
  const eliminar = async (fid) => {
    try {
      await api.eliminarFoto(fid)
      setMsg({ type: 'success', text: 'Fotografía eliminada.' })
      cargar()
    } catch (e) { setMsg({ type: 'danger', text: mensajeError(e) }) }
  }

  const esStaff = ['ENCARGADO', 'ADMINISTRADOR'].includes(sesion.rol)
  const lista = fotos || []
  const pendientes = lista.filter((f) => f.estado === 'CARGADA')
  const confirmada = lista.some((f) => f.estado === 'CONFIRMADA')
  // Paso actual del ProcessSteps según el estado del flujo.
  const pasoActual = subiendo ? 2 : archivo ? 1 : pendientes.length ? 3 : confirmada ? 4 : 0

  return (
    <section className="panel-section" aria-labelledby="titulo-fotografia">
      <PanelHeader
        id="titulo-fotografia"
        title="Mi fotografía"
        description="Selecciona, revisa y carga una imagen JPG o PNG. La confirmación final es presencial."
        actions={tid && (
          <>
            {/* Input file oculto: el botón visible dispara el click. */}
            <input ref={inputRef} id="foto-input" type="file" accept="image/jpeg,image/png" className="d-none" onChange={seleccionar} />
            <button type="button" className="btn btn-outline-primary btn-sm" onClick={() => inputRef.current.click()}>
              Seleccionar fotografía
            </button>
          </>
        )}
      />
      <div className="panel-body">
        <ProcessSteps steps={['Seleccionar archivo', 'Revisar requisitos', 'Cargar fotografía', 'Confirmación presencial']} current={pasoActual} />
        <InlineNotice type={msg?.type}>{msg?.text}</InlineNotice>
        {!tid && <InlineNotice type="warning">La cuenta no tiene titular asociado.</InlineNotice>}
        {!!pendientes.length && (
          <InlineNotice type="warning">
            {pendientes.length} fotografía(s) pendiente(s). Deben confirmarse en la unidad durante la atención presencial.
          </InlineNotice>
        )}

        {fotos === undefined && tid ? <LoadingBlock label="Cargando fotografías" lines={3} /> : (
          <>
            {/* Panel de revisión: vista previa con guía de encuadre + checklist. */}
            <div className="photo-flow">
              <div className="photo-preview-box">
                <div className="photo-preview-media">
                  {archivoUrl ? (
                    <div className="photo-frame-wrap photo-preview-34">
                      <img src={archivoUrl} alt="Vista previa de la fotografía seleccionada"
                           style={{ width: '100%', height: '100%', objectFit: 'cover', display: 'block' }} />
                      {/* Guía dashed 3:4 para encuadrar el rostro del carné. */}
                      <div className="photo-guide" aria-hidden="true" />
                    </div>
                  ) : (
                    <div className="photo-preview-empty">Selecciona un archivo para revisarlo antes de cargarlo.</div>
                  )}
                </div>
                {archivo && (
                  <div className="photo-file-meta">
                    {archivo.name}, {(archivo.size / 1024 / 1024).toFixed(2)} MB
                  </div>
                )}
              </div>
              <div>
                <h2 className="h6">Requisitos de la imagen</h2>
                <p className="small text-muted">Encuadra tu rostro dentro de la guía: el carné usa proporción 3:4.</p>
                <ul className="requirement-list" aria-live="polite">
                  <li className={`requirement-item ${archivo ? formatoValido ? 'ok' : 'fail' : ''}`}>
                    <span className="requirement-mark">{archivo ? formatoValido ? 'OK' : 'X' : ''}</span>
                    Formato JPG o PNG
                  </li>
                  <li className={`requirement-item ${archivo ? tamanoValido ? 'ok' : 'fail' : ''}`}>
                    <span className="requirement-mark">{archivo ? tamanoValido ? 'OK' : 'X' : ''}</span>
                    Tamaño máximo de {maxMb} MB
                  </li>
                  <li className={`requirement-item ${archivoUrl ? 'ok' : ''}`}>
                    <span className="requirement-mark">{archivoUrl ? 'OK' : ''}</span>
                    Vista previa legible antes de cargar
                  </li>
                </ul>
                {archivo && (!formatoValido || !tamanoValido) && (
                  <InlineNotice type="danger">
                    Corrige el formato o el tamaño antes de continuar. El servidor aplicará la misma validación.
                  </InlineNotice>
                )}
                <div className="d-flex gap-2 flex-wrap mt-3">
                  <button type="button" className="btn btn-primary" disabled={!puedeSubir} onClick={subir}>
                    {subiendo ? 'Cargando fotografía...' : 'Cargar fotografía'}
                  </button>
                  {archivo && <button type="button" className="btn btn-outline-secondary" onClick={limpiarSeleccion}>Cancelar selección</button>}
                </div>
                <p className="small text-muted mt-3 mb-0">
                  La carga no ocurre al elegir el archivo. Primero puedes revisar la imagen y cancelar la selección.
                </p>
              </div>
            </div>

            {/* Historial de fotos: grid con estado; acciones solo para staff. */}
            <h2 className="h6 mt-4">Historial de fotografías</h2>
            {!!lista.length && (
              <div className="photo-grid">
                {lista.map((f) => (
                  <div className="photo-item" key={f.id}>
                    <button type="button" className="photo-select-button" onClick={() => setVista(vista === f.id ? null : f.id)}
                            aria-expanded={vista === f.id}>
                      <FotoImg fid={f.id} alt={`Fotografía ${f.id}`} />
                    </button>
                    <div className="small mt-2 text-center">
                      <StatusBadge value={f.estado} />
                      <div className="text-muted mt-1" style={{ fontSize: 11 }}>#{f.id}, {f.formato}</div>
                    </div>
                    {esStaff && f.estado === 'CARGADA' && (
                      <div className="d-flex gap-1 justify-content-center mt-2">
                        <button type="button" className="btn btn-success btn-sm" onClick={() => confirmar(f.id)}>Confirmar</button>
                        <button type="button" className="btn btn-outline-danger btn-sm" onClick={() => eliminar(f.id)}>Quitar</button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
            {!lista.length && tid && (
              <EmptyState title="Sin fotografías registradas">
                Selecciona una imagen para iniciar el proceso de carné institucional.
              </EmptyState>
            )}
            {/* Foto ampliada al hacer click en una del historial. */}
            {vista && (
              <div className="mt-3 text-center">
                <FotoImg fid={vista} alt="Fotografía ampliada" />
              </div>
            )}
          </>
        )}
      </div>
    </section>
  )
}
