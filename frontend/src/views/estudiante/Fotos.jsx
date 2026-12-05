import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '../../api'
import FotoImg from '../../components/ui/FotoImg.jsx'
import { EmptyState, InlineNotice, LoadingBlock, StatusBadge } from '../../components/ui/Feedback.jsx'
import { PanelHeader, ProcessSteps } from '../../components/ui/Panel.jsx'
import { mensajeError } from '../../i18n/errores'

export default function Fotos({ sesion }) {
  const [fotos, setFotos] = useState(undefined)
  const [msg, setMsg] = useState(null)
  const [vista, setVista] = useState(null)
  const [archivo, setArchivo] = useState(null)
  const [archivoUrl, setArchivoUrl] = useState(null)
  const [subiendo, setSubiendo] = useState(false)
  const inputRef = useRef()
  const tid = sesion.titular_id
  const maxBytes = 5 * 1024 * 1024

  const cargar = useCallback(() => {
    if (!tid) return
    api.fotos(tid).then((d) => setFotos(d.items)).catch((e) => {
      setFotos([])
      setMsg({ type: 'danger', text: mensajeError(e) })
    })
  }, [tid])
  useEffect(cargar, [cargar])

  useEffect(() => {
    if (!archivo) {
      setArchivoUrl(null)
      return undefined
    }
    const url = URL.createObjectURL(archivo)
    setArchivoUrl(url)
    return () => URL.revokeObjectURL(url)
  }, [archivo])

  const formatoValido = archivo
    ? ['image/jpeg', 'image/png'].includes(archivo.type) || /\.(jpe?g|png)$/i.test(archivo.name)
    : false
  const tamanoValido = archivo ? archivo.size <= maxBytes : false
  const puedeSubir = !!archivo && formatoValido && tamanoValido && !subiendo

  const seleccionar = (e) => {
    const f = e.target.files?.[0]
    setMsg(null)
    setArchivo(f || null)
  }

  const limpiarSeleccion = () => {
    setArchivo(null)
    if (inputRef.current) inputRef.current.value = ''
  }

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

  const confirmar = async (fid) => {
    try {
      await api.confirmarFoto(fid, true)
      setMsg({ type: 'success', text: 'Fotografía confirmada.' })
      cargar()
    } catch (e) { setMsg({ type: 'danger', text: mensajeError(e) }) }
  }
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
  const pasoActual = subiendo ? 2 : archivo ? 1 : pendientes.length ? 3 : confirmada ? 4 : 0

  return (
    <section className="panel-section" aria-labelledby="titulo-fotografia">
      <PanelHeader
        id="titulo-fotografia"
        title="Mi fotografía"
        description="Selecciona, revisa y carga una imagen JPG o PNG. La confirmación final es presencial."
        actions={tid && (
          <>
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
            <div className="photo-flow">
              <div className="photo-preview-box">
                <div className="photo-preview-media">
                  {archivoUrl ? (
                    <div className="photo-frame-wrap photo-preview-34">
                      <img src={archivoUrl} alt="Vista previa de la fotografía seleccionada"
                           style={{ width: '100%', height: '100%', objectFit: 'cover', display: 'block' }} />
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
                    Tamaño máximo de 5 MB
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
