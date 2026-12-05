import { Component, useCallback, useEffect, useRef, useState } from 'react'
import QRCode from 'qrcode'
import { api, ApiError, API_BASE } from './api'

// crypto.randomUUID solo existe en contexto seguro (https/localhost);
// en previews http o navegadores viejos hay que usar un fallback.
const nuevaIdemKey = () =>
  globalThis.crypto?.randomUUID?.()
  ?? `${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}${Math.random().toString(36).slice(2)}`

// Sin boundary, un error de render en cualquier vista deja la app en blanco.
class ErrorBoundary extends Component {
  constructor(props) { super(props); this.state = { error: null } }
  static getDerivedStateFromError(error) { return { error } }
  render() {
    if (this.state.error) {
      return (
        <div className="card"><div className="card-body text-center py-5">
          <h2 className="h5 mb-2">Esta vista no pudo cargarse</h2>
          <p className="text-muted small mb-3">{String(this.state.error?.message || this.state.error)}</p>
          <button className="btn btn-primary btn-sm"
                  onClick={() => { this.setState({ error: null }); location.reload() }}>
            Recargar aplicación
          </button>
        </div></div>
      )
    }
    return this.props.children
  }
}

const IDP_AUTH = import.meta.env.VITE_IDP_AUTHORIZE_URL || ''
const IDP_CLIENT = import.meta.env.VITE_IDP_CLIENT_ID || 'carne-pwa'
const IDP_REDIRECT = import.meta.env.VITE_IDP_REDIRECT_URI || `${location.origin}/`

const ROL_LABEL = { ESTUDIANTE: 'Estudiante', DOCENTE: 'Docente', EMPLEADO: 'Empleado', ENCARGADO: 'Encargado', ADMINISTRADOR: 'Administrador' }

const STATUS_TONES = {
  ACTIVO: 'success', CONFIRMADA: 'success', EMITIDO: 'success', ATENDIDA: 'success',
  CARGADA: 'warning', PENDIENTE: 'warning',
  INACTIVO: 'danger', CANCELADA: 'neutral', RECHAZADA: 'danger', IMPRESO: 'info',
}

function statusTone(value) {
  return STATUS_TONES[String(value || '').toUpperCase()] || 'neutral'
}

function StatusBadge({ value, children, tone }) {
  return <span className={`status-badge status-${tone || statusTone(value)}`}>{children || value || 'Sin estado'}</span>
}

function InlineNotice({ type = 'info', children, className = '' }) {
  if (!children) return null
  return <div className={`inline-notice ${type} ${className}`} role={type === 'danger' ? 'alert' : 'status'}>{children}</div>
}

function LoadingBlock({ label = 'Cargando información', lines = 3 }) {
  return (
    <div className="skeleton-block" role="status" aria-live="polite">
      <div className="loading-label">{label}</div>
      {Array.from({ length: lines }).map((_, i) => (
        <div key={i} className={`skeleton-line ${i === 0 ? 'short' : i === lines - 1 ? 'medium' : ''}`} />
      ))}
    </div>
  )
}

function EmptyState({ title, children, action }) {
  return (
    <div className="empty-state">
      <p className="empty-state-title">{title}</p>
      <p className="empty-state-text">{children}</p>
      {action && <div className="mt-3">{action}</div>}
    </div>
  )
}

function PanelHeader({ title, description, actions, id }) {
  return (
    <div className="panel-header">
      <div>
        <h2 className="panel-title" id={id}>{title}</h2>
        {description && <p className="panel-description">{description}</p>}
      </div>
      {actions && <div className="d-flex align-items-center gap-2 flex-wrap">{actions}</div>}
    </div>
  )
}

function PaginationControls({ pagina, total, porPagina, onChange }) {
  const totalPaginas = Math.max(1, Math.ceil(total / porPagina))
  if (total <= porPagina) return null
  return (
    <div className="pagination-controls" aria-label="Paginación de resultados">
      <button type="button" className="btn btn-outline-secondary btn-sm" disabled={pagina === 0} onClick={() => onChange(pagina - 1)}>Anterior</button>
      <span className="small text-muted">Página {pagina + 1} de {totalPaginas} · {total} resultado(s)</span>
      <button type="button" className="btn btn-outline-secondary btn-sm" disabled={pagina >= totalPaginas - 1} onClick={() => onChange(pagina + 1)}>Siguiente</button>
    </div>
  )
}

function ProcessSteps({ steps, current }) {
  return (
    <ol className="process-steps" aria-label="Progreso del trámite">
      {steps.map((label, index) => {
        const state = index < current ? 'done' : index === current ? 'current' : ''
        return (
          <li key={label} className={`process-step ${state}`} aria-current={index === current ? 'step' : undefined}>
            <span className="process-step-number">{index + 1}</span>
            <span className="process-step-label">{label}</span>
          </li>
        )
      })}
    </ol>
  )
}

// ============================================================
// Login
// ============================================================

function Login({ onLogin }) {
  const [code, setCode] = useState('')
  const [verifier, setVerifier] = useState('')
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)

  const entrar = async (e) => {
    e.preventDefault()
    setBusy(true); setErr('')
    try {
      await onLogin(code.trim(), verifier.trim() || 'dev-verifier')
    } catch (e2) {
      setErr(`${e2.status ?? ''} ${e2.message}`)
    } finally { setBusy(false) }
  }

  return (
    <div className="container py-5" style={{ maxWidth: 430 }}>
      <div className="card shadow">
        <div className="card-body p-4">
          <div className="text-center mb-4">
            <div className="fw-bold mb-2" style={{ color: 'var(--md-primary)', letterSpacing: '.08em' }}>UE</div>
            <h1 className="h4 mb-1">Carné Institucional</h1>
            <p className="text-muted small mb-0">Universidad Experimental, TPI115</p>
          </div>
          {IDP_AUTH ? (
            <a className="btn btn-primary w-100" href={
              `${IDP_AUTH}?client_id=${IDP_CLIENT}&redirect_uri=${encodeURIComponent(IDP_REDIRECT)}&response_type=code&scope=openid profile&code_challenge_method=S256`
            }>Ingresar con la cuenta institucional</a>
          ) : (
            <form onSubmit={entrar}>
              <label className="form-label small" htmlFor="login-code">Identificador (modo desarrollo)</label>
              <input id="login-code" className="form-control mb-2" value={code} onChange={(e) => setCode(e.target.value)}
                placeholder="ST24001" required autoFocus />
              <label className="form-label small" htmlFor="login-verifier">code_verifier</label>
              <input id="login-verifier" className="form-control mb-3" value={verifier} onChange={(e) => setVerifier(e.target.value)}
                placeholder="(opcional en dev)" />
              <button className="btn btn-primary w-100" disabled={busy}>
                {busy ? 'Canjeando...' : 'Canjear código'}
              </button>
              <p className="text-muted small mt-3 mb-0">
                Pruebas: <code>estudiante_test</code>, <code>encargado_test</code>, <code>admin_test</code>
                {' '}o cualquier identificador (ST24001, EG24069).
              </p>
            </form>
          )}
          {err && <div className="alert alert-danger small mt-3 mb-0 py-2">{err}</div>}
          <p className="text-muted small mt-3 mb-0 text-center">
            Sesión de 8 h con cookies HttpOnly; el backend canjea el código en el IdP.
          </p>
        </div>
      </div>
    </div>
  )
}

// ============================================================
// Vistas de usuario
// ============================================================

function Dashboard({ sesion }) {
  const [exp, setExp] = useState(null)
  const [carne, setCarne] = useState(undefined)
  const [citas, setCitas] = useState([])
  const [pendientes, setPendientes] = useState(null)
  const esStaff = ['ENCARGADO', 'ADMINISTRADOR'].includes(sesion.rol)
  useEffect(() => {
    if (sesion.titular_id) {
      api.miExpediente().then(setExp).catch(() => {})
      api.carneDeTitular(sesion.titular_id).then(setCarne).catch(() => setCarne(null))
      api.misCitas().then((d) => setCitas(d.items || [])).catch(() => {})
    }
    if (esStaff) api.fotosPendientes().then((d) => setPendientes(d.items.length)).catch(() => setPendientes(0))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sesion])
  const proxima = citas.find((c) => c.estado === 'CONFIRMADA')
  const valorCarne = carne === undefined ? 'Cargando' : carne ? carne.codigo : 'Sin emitir'
  const detalleCarne = carne === undefined
    ? 'Consultando estado del carné'
    : carne ? `${carne.estado}, vence ${carne.fecha_vencimiento}` : 'Acude a la unidad para generarlo'
  return (
    <div>
      <div className="mb-4">
        <h2 className="h4 mb-1">Hola, {exp?.nombre_completo?.split(' ')[0] || sesion.sub}</h2>
        <p className="text-muted mb-0">
          <span className={`rol-chip rol-${sesion.rol}`}>{ROL_LABEL[sesion.rol] || sesion.rol}</span>
          {exp && <> <span className="ms-2"><code>{exp.identificador}</code>, {exp.tipo}</span></>}
        </p>
      </div>
      <div className="summary-grid">
        {sesion.titular_id && (<>
          <section className="summary-panel" aria-labelledby="resumen-carne">
            <div className="summary-label" id="resumen-carne">Carné</div>
            <div className="summary-value">{valorCarne}</div>
            <div className="summary-meta">{detalleCarne}</div>
          </section>
          <section className="summary-panel" aria-labelledby="resumen-cita">
            <div className="summary-label" id="resumen-cita">Próxima cita</div>
            <div className="summary-value">{proxima ? <code>{proxima.comprobante}</code> : 'Ninguna'}</div>
            <div className="summary-meta">{proxima ? `Franja ${proxima.franja_id}, ${proxima.estado}` : 'Agenda en la pestaña Citas'}</div>
          </section>
          <section className="summary-panel" aria-labelledby="resumen-academico">
            <div className="summary-label" id="resumen-academico">Calidad académica</div>
            <div className="summary-value">{exp?.datos_academicos?.calidad || 'Sin datos'}</div>
            <div className="summary-meta">
              {exp?.datos_academicos?.cum != null ? `CUM ${exp.datos_academicos.cum}` : 'Sin datos académicos registrados'}
            </div>
          </section>
        </>)}
        {esStaff && (<>
          <section className="summary-panel" aria-labelledby="resumen-fotos">
            <div className="summary-label" id="resumen-fotos">Fotos por confirmar</div>
            <div className="summary-value">{pendientes === null ? 'Cargando' : pendientes}</div>
            <div className="summary-meta">Atención presencial pendiente</div>
          </section>
          <section className="summary-panel" aria-labelledby="resumen-tramites">
            <div className="summary-label" id="resumen-tramites">Trámites de staff</div>
            <div className="summary-value">Carnés y cartas</div>
            <div className="summary-meta">Disponibles desde las pestañas operativas</div>
          </section>
        </>)}
        {sesion.rol === 'ADMINISTRADOR' && (
          <section className="summary-panel" aria-labelledby="resumen-admin">
            <div className="summary-label" id="resumen-admin">Administración</div>
            <div className="summary-value">Entorno y bitácora</div>
            <div className="summary-meta">Configuración y auditoría del sistema</div>
          </section>
        )}
      </div>
    </div>
  )
}

function Expediente({ sesion }) {
  const [exp, setExp] = useState(null)
  const [form, setForm] = useState({ telefono: '', correo: '', direccion: '' })
  const [msg, setMsg] = useState('')
  // OJO: useEffect no debe recibir una función que retorne Promise. React la
  // guarda como cleanup y revienta al desmontar ("promise is not a function").
  const cargar = useCallback(() => {
    api.miExpediente().then((d) => {
      setExp(d); setForm({ telefono: d.telefono || '', correo: d.correo || '', direccion: d.direccion || '' })
    }).catch((e) => setMsg(e.message))
  }, [])
  useEffect(cargar, [cargar])
  if (!exp) return <p className="text-muted">{msg || 'Cargando…'}</p>
  const guardar = async () => {
    try { await api.miContacto(form); setMsg('Contacto actualizado'); cargar() }
    catch (e) { setMsg(e.message) }
  }
  const fila = (k, v) => (<><dt className="col-sm-3">{k}</dt><dd className="col-sm-9">{v ?? 'Sin dato'}</dd></>)
  return (
    <div className="card"><div className="card-body">
      <h2 className="h5">Mi expediente</h2>
      <dl className="row">
        {fila('Nombre', exp.nombre_completo)}
        {fila('Identificador', <code>{exp.identificador}</code>)}
        {fila('Tipo', exp.tipo)}
        {fila('Estado', <span className={`badge ${exp.estado === 'ACTIVO' ? 'text-bg-success' : 'text-bg-danger'}`}>{exp.estado}</span>)}
        {exp.datos_academicos && (<>
          {fila('Calidad', exp.datos_academicos.calidad)}
          {fila('CUM', exp.datos_academicos.cum ?? 'Sin dato')}
          {fila('Carrera', exp.datos_academicos.carrera_finalizada ? 'Finalizada' : 'En curso')}
          {fila('Cuota mensual', exp.datos_academicos.cuota_mensual != null ? `$${exp.datos_academicos.cuota_mensual}` : 'Sin dato')}
        </>)}
        {fila('Facultad', exp.facultad_codigo)}
        {fila('Escuela', exp.escuela_codigo)}
        {fila('Carrera (código)', exp.carrera_codigo)}
      </dl>
      <h3 className="h6 mt-3">Contacto (editable)</h3>
      <div className="row g-2" style={{ maxWidth: 560 }}>
        {['telefono', 'correo', 'direccion'].map((k) => (
          <div className="col-md-4" key={k}>
            <label className="form-label small text-capitalize">{k}</label>
            <input className="form-control form-control-sm" value={form[k]}
              onChange={(e) => setForm({ ...form, [k]: e.target.value })} />
          </div>
        ))}
      </div>
      <button className="btn btn-primary btn-sm mt-2" onClick={guardar}>Guardar</button>
      {msg && <span className="text-muted small ms-2">{msg}</span>}
    </div></div>
  )
}

function Fotos({ sesion }) {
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
      setMsg({ type: 'danger', text: e.message })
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
      setMsg({ type: 'danger', text: e2.message })
    } finally {
      setSubiendo(false)
    }
  }

  const confirmar = async (fid) => {
    try {
      await api.confirmarFoto(fid, true)
      setMsg({ type: 'success', text: 'Fotografía confirmada.' })
      cargar()
    } catch (e) { setMsg({ type: 'danger', text: e.message }) }
  }
  const eliminar = async (fid) => {
    try {
      await api.eliminarFoto(fid)
      setMsg({ type: 'success', text: 'Fotografía eliminada.' })
      cargar()
    } catch (e) { setMsg({ type: 'danger', text: e.message }) }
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
                    <img src={archivoUrl} alt="Vista previa de la fotografía seleccionada" />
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
                <h3 className="h6">Requisitos de la imagen</h3>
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

            <h3 className="h6 mt-4">Historial de fotografías</h3>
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

function Carne({ sesion }) {
  const [carne, setCarne] = useState(undefined)
  const [err, setErr] = useState('')
  useEffect(() => {
    if (!sesion.titular_id) {
      setCarne(null)
      return
    }
    api.carneDeTitular(sesion.titular_id).then(setCarne).catch((e) => {
      if (e.status === 404) setCarne(null)
      else setErr(e.message)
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
        description="Vista previa del documento emitido y acciones disponibles."
        actions={<StatusBadge value={carne.estado} />}
      />
      <div className="panel-body">
        <ProcessSteps steps={['Fotografía confirmada', 'Carné emitido', 'Impresión y verificación']} current={2} />
        <div className="d-flex gap-3 align-items-start flex-wrap">
          <CarnetCard carne={carne} />
          <div className="d-flex flex-column gap-2" style={{ minWidth: 230 }}>
            <button type="button" className="btn btn-primary" onClick={() => window.print()}>Imprimir carné</button>
            <div className="small text-muted">
              <div>Emitido: {carne.fecha_emision?.slice(0, 10)}</div>
              <div>Vence: {carne.fecha_vencimiento}</div>
              <div className="mt-2">Verificación pública: <code>/carnes/{carne.codigo}/verificacion</code></div>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}

function Citas() {
  const [franjas, setFranjas] = useState(undefined)
  const [citas, setCitas] = useState(undefined)
  const [msg, setMsg] = useState(null)
  const [accion, setAccion] = useState('')
  const cargar = useCallback(() => {
    api.franjas().then((d) => setFranjas(d.items)).catch((e) => {
      setFranjas([])
      setMsg({ type: 'danger', text: e.message })
    })
    api.misCitas().then((d) => setCitas(d.items)).catch(() => setCitas([]))
  }, [])
  useEffect(cargar, [cargar])
  const reservar = async (fid) => {
    setAccion(`reservar-${fid}`)
    setMsg(null)
    try {
      await api.crearCita(fid)
      setMsg({ type: 'success', text: 'Cita confirmada.' })
      cargar()
    } catch (e) { setMsg({ type: 'danger', text: e.message }) }
    finally { setAccion('') }
  }
  const cancelar = async (cid) => {
    setAccion(`cancelar-${cid}`)
    setMsg(null)
    try {
      await api.cancelarCita(cid)
      setMsg({ type: 'success', text: 'Cita cancelada.' })
      cargar()
    } catch (e) { setMsg({ type: 'danger', text: e.message }) }
    finally { setAccion('') }
  }
  return (
    <section className="panel-section">
      <PanelHeader
        title="Citas para fotografía"
        description="Reserva una franja para la toma o confirmación presencial de fotografía."
      />
      <div className="panel-body">
        <InlineNotice type={msg?.type}>{msg?.text}</InlineNotice>
        <div className="row g-4">
          <div className="col-lg-6">
            <h3 className="h6">Mis citas</h3>
            {citas === undefined ? <LoadingBlock label="Cargando citas" lines={2} /> : (
              <ul className="list-group">
                {citas.map((c) => (
                  <li key={c.id} className="list-group-item d-flex justify-content-between align-items-center gap-2 flex-wrap">
                    <span><code>{c.comprobante}</code>, franja {c.franja_id}</span>
                    <span className="d-flex align-items-center gap-2">
                      <StatusBadge value={c.estado} />
                      {c.estado === 'CONFIRMADA' && (
                        <button type="button" className="btn btn-outline-danger btn-sm" disabled={accion === `cancelar-${c.id}`} onClick={() => cancelar(c.id)}>
                          {accion === `cancelar-${c.id}` ? 'Cancelando...' : 'Cancelar'}
                        </button>
                      )}
                    </span>
                  </li>
                ))}
                {!citas.length && <li className="list-group-item"><EmptyState title="Sin citas registradas">Reserva una franja disponible para continuar con el proceso.</EmptyState></li>}
              </ul>
            )}
          </div>
          <div className="col-lg-6">
            <h3 className="h6">Franjas disponibles</h3>
            {franjas === undefined ? <LoadingBlock label="Cargando franjas" lines={3} /> : (
              <ul className="list-group">
                {franjas.map((f) => (
                  <li key={f.id} className="list-group-item d-flex justify-content-between align-items-center gap-2 flex-wrap">
                    <span>{f.fecha}, {String(f.hora_inicio).slice(0, 5)} a {String(f.hora_fin).slice(0, 5)}</span>
                    <span className="d-flex align-items-center gap-2">
                      <StatusBadge value={f.disponibles > 0 ? 'Disponible' : 'Agotado'} tone={f.disponibles > 0 ? 'success' : 'danger'}>{f.disponibles}/{f.cupo_max} cupos</StatusBadge>
                      <button type="button" className="btn btn-primary btn-sm" disabled={f.disponibles <= 0 || accion === `reservar-${f.id}`} onClick={() => reservar(f.id)}>
                        {accion === `reservar-${f.id}` ? 'Reservando...' : 'Reservar'}
                      </button>
                    </span>
                  </li>
                ))}
                {!franjas.length && <li className="list-group-item"><EmptyState title="Sin franjas programadas">No hay horarios publicados por el momento.</EmptyState></li>}
              </ul>
            )}
          </div>
        </div>
      </div>
    </section>
  )
}

function Carta({ sesion }) {
  const [carta, setCarta] = useState(undefined)
  const [err, setErr] = useState('')
  useEffect(() => {
    if (!sesion.titular_id) { setCarta(null); return }
    api.cartaDeTitular(sesion.titular_id).then(setCarta).catch((e) => {
      if (e.status === 404) setCarta(null); else setErr(e.message)
    })
  }, [sesion.titular_id])
  if (err) return <p className="text-danger">{err}</p>
  if (carta === undefined) return <p className="text-muted">Cargando…</p>
  return (
    <div className="card"><div className="card-body">
      <h2 className="h5">Carta de egresado</h2>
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
        <div>
          <p className="text-muted small">
            Solo para egresados con carrera finalizada y CUM ≥ 7.0. La emisión la realiza
            el Encargado tras verificar solvencias en la unidad.
          </p>
          {!sesion.titular_id && <p className="small text-muted mb-0">La cuenta no tiene titular asociado.</p>}
        </div>
      )}
    </div></div>
  )
}

// ============================================================
// Componentes compartidos de staff
// ============================================================

const PRINT_CSS = `@media print {
  body * { visibility: hidden; }
  .carnet-print, .carnet-print * { visibility: visible; }
  .carnet-print { position: fixed; top: 0; left: 0; width: 85.6mm; height: 54mm;
                  box-shadow: none !important; border: 1px solid #000; }
}`

function CarnetCard({ carne }) {
  const [qr, setQr] = useState(null)
  useEffect(() => {
    setQr(null)
    if (carne?.datos_qr) {
      QRCode.toDataURL(carne.datos_qr, { width: 120, margin: 0 })
        .then(setQr).catch(() => {})
    }
  }, [carne?.datos_qr])
  if (!carne) return null
  return (
    <>
      <style>{PRINT_CSS}</style>
      <div className="carnet-print card shadow-sm" style={{ width: 340 }}>
        <div className="card-body p-2 d-flex gap-2" style={{ fontSize: 12 }}>
          <div className="flex-shrink-0">
            <FotoImg fid={carne.fotografia_id} alt="foto titular" />
          </div>
          <div className="flex-grow-1 min-w-0">
            <div className="fw-bold text-uppercase" style={{ fontSize: 11, letterSpacing: 1 }}>
              Universidad Experimental
            </div>
            <div className="fw-bold">{carne.titular}</div>
            <div><code>{carne.identificador}</code> · {carne.tipo_tramite}</div>
            <div className="mt-1">
              <span className="fs-5 fw-bold font-monospace">{carne.codigo}</span>
              <span className={`badge ms-2 ${carne.estado === 'EMITIDO' ? 'text-bg-success' : 'text-bg-secondary'}`}>{carne.estado}</span>
            </div>
            <div className="text-muted" style={{ fontSize: 10 }}>
              Vence: {carne.fecha_vencimiento} · ${Number(carne.monto_derecho ?? 0).toFixed(2)}
            </div>
          </div>
          <div className="flex-shrink-0 text-center">
            {qr && <img src={qr} alt="QR" style={{ width: 84, height: 84 }} />}
            <div style={{ fontSize: 9 }}>Verifique en /carnes/verificacion</div>
          </div>
        </div>
      </div>
    </>
  )
}

function FotoImg({ fid, alt = 'foto' }) {
  const [url, setUrl] = useState(null)
  useEffect(() => {
    let obj = null, dead = false
    api.fotoContenido(fid).then((r) => r.blob()).then((b) => {
      obj = URL.createObjectURL(b)
      if (!dead) setUrl(obj)
    }).catch(() => {})
    return () => { dead = true; if (obj) URL.revokeObjectURL(obj) }
  }, [fid])
  if (!url) return <div className="foto-frame" style={{ width: 110, height: 140 }}>…</div>
  return <img src={url} alt={alt} style={{ width: 110, height: 140, objectFit: 'cover', borderRadius: 8, border: '1px solid var(--md-divider)' }} />
}

function SelectorTitular({ onElegir, placeholder = 'Identificador o nombre del titular' }) {
  const [q, setQ] = useState('')
  const [items, setItems] = useState([])
  const [msg, setMsg] = useState('')
  const buscar = async (e) => {
    e?.preventDefault()
    try {
      const d = await api.titulares({ q, tamano: 8 })
      setItems(d.items || [])
      setMsg('')
    } catch (e2) { setMsg(e2.message) }
  }
  return (
    <div className="mb-3">
      <form className="d-flex gap-2 align-items-end flex-wrap" onSubmit={buscar}>
        <div style={{ maxWidth: 360, flex: '1 1 240px' }}>
          <label className="form-label small" htmlFor="selector-titular-busqueda">Buscar titular</label>
          <input id="selector-titular-busqueda" className="form-control"
                 placeholder={placeholder} value={q} onChange={(e) => setQ(e.target.value)} />
        </div>
        <button type="submit" className="btn btn-outline-primary">Buscar</button>
      </form>
      {msg && <p className="small text-danger mt-1 mb-0">{msg}</p>}
      {!!items.length && (
        <ul className="list-group list-group-flush small mt-2" style={{ maxWidth: 560 }}>
          {items.map((t) => (
            <li key={t.id} className="list-group-item py-2">
              <button type="button" className="btn btn-link p-0 text-start text-decoration-none" style={{ color: 'inherit' }}
                      onClick={() => { onElegir(t); setItems([]) }}>
                <code>{t.identificador}</code> · {t.nombre_completo} · {t.tipo}
              </button>
              <StatusBadge value={t.estado} />
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

function PanelSolvencias({ solvencia, multas }) {
  const fila = (label, s, detalle) => (
    <tr key={label}>
      <td>{label}</td>
      <td>
        {!s || s.disponible === false
          ? <span className="badge text-bg-secondary">No disponible</span>
          : s.solvente
            ? <span className="badge text-bg-success">Solvente</span>
            : <span className="badge text-bg-danger">Con adeudo</span>}
      </td>
      <td className="small text-muted">{detalle}</td>
    </tr>
  )
  const rubros = solvencia?.rubros?.length
    ? solvencia.rubros.map((r) => `${r.concepto ?? r} $${r.monto ?? ''}`).join(', ')
    : (solvencia?.rubros ?? []).join(', ')
  const listaMultas = multas?.multas?.length
    ? multas.multas.map((m) => `${m.concepto ?? 'Multa'} $${m.monto ?? ''}`).join(', ')
    : ''
  return (
    <table className="table table-sm small mb-0">
      <thead><tr><th>Sistema</th><th>Estado</th><th>Detalle</th></tr></thead>
      <tbody>
        {fila('Colecturía (solvencia)', solvencia, rubros)}
        {fila('Biblioteca (multas)', multas, listaMultas)}
      </tbody>
    </table>
  )
}

// ---------- Fig. 17: Gestionar foto (Encargado) ----------

function GestionarFotos() {
  const [items, setItems] = useState(undefined)
  const [msg, setMsg] = useState(null)
  const [seleccionadas, setSeleccionadas] = useState(new Set())
  const [procesando, setProcesando] = useState(false)
  const [pagina, setPagina] = useState(0)
  const cargar = useCallback(() => {
    setItems(undefined)
    setSeleccionadas(new Set())
    api.fotosPendientes().then((d) => setItems(d.items)).catch((e) => {
      setItems([])
      setMsg({ type: 'danger', text: e.message })
    })
  }, [])
  useEffect(cargar, [cargar])

  const confirmar = async (fid) => {
    setProcesando(true)
    try {
      await api.confirmarFoto(fid, true)
      setMsg({ type: 'success', text: 'Fotografía confirmada.' })
      cargar()
    } catch (e) { setMsg({ type: 'danger', text: e.message }) }
    finally { setProcesando(false) }
  }
  const quitar = async (fid) => {
    setProcesando(true)
    try {
      await api.eliminarFoto(fid)
      setMsg({ type: 'success', text: 'Fotografía eliminada.' })
      cargar()
    } catch (e) { setMsg({ type: 'danger', text: e.message }) }
    finally { setProcesando(false) }
  }

  const alternar = (fid) => {
    const next = new Set(seleccionadas)
    if (next.has(fid)) next.delete(fid)
    else next.add(fid)
    setSeleccionadas(next)
  }
  const alternarTodas = () => {
    const idsPagina = listaPagina.map((f) => f.id)
    const todas = idsPagina.length && idsPagina.every((id) => seleccionadas.has(id))
    const next = new Set(seleccionadas)
    if (todas) idsPagina.forEach((id) => next.delete(id))
    else idsPagina.forEach((id) => next.add(id))
    setSeleccionadas(next)
  }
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
      } catch (e) { errores.push(`#${fid}: ${e.message}`) }
    }
    setProcesando(false)
    if (errores.length) setMsg({ type: 'danger', text: `${ok} confirmada(s). Errores: ${errores.join(' | ')}` })
    else setMsg({ type: 'success', text: `${ok} fotografía(s) confirmada(s).` })
    cargar()
  }

  const lista = items || []
  const porPagina = 12
  const totalPaginas = Math.max(1, Math.ceil(lista.length / porPagina))
  const paginaActual = Math.min(pagina, totalPaginas - 1)
  const listaPagina = lista.slice(paginaActual * porPagina, (paginaActual + 1) * porPagina)
  return (
    <section className="panel-section">
      <PanelHeader
        title="Gestionar fotografías"
        description="Cola de fotografías cargadas que requieren confirmación presencial."
        actions={<button type="button" className="btn btn-outline-primary btn-sm" onClick={cargar} disabled={items === undefined || procesando}>Actualizar</button>}
      />
      <div className="panel-body">
        <InlineNotice type={msg?.type}>{msg?.text}</InlineNotice>
        {items === undefined ? <LoadingBlock label="Cargando cola de fotografías" lines={4} /> : (
          <>
            {!!lista.length && (
              <div className="batch-bar">
                <label className="d-flex align-items-center gap-2 mb-0">
                  <input type="checkbox" className="form-check-input mt-0" checked={!!listaPagina.length && listaPagina.every((f) => seleccionadas.has(f.id))}
                         onChange={alternarTodas} aria-label="Seleccionar todas las fotografías" />
                  <span>{seleccionadas.size} seleccionada(s)</span>
                </label>
                <button type="button" className="btn btn-success btn-sm" disabled={!seleccionadas.size || procesando} onClick={confirmarLote}>
                  {procesando ? 'Procesando...' : 'Confirmar seleccionadas'}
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
                          <button type="button" className="btn btn-success btn-sm me-1" disabled={procesando} onClick={() => confirmar(f.id)}>Confirmar</button>
                          {!f.vinculada_a_carne &&
                            <button type="button" className="btn btn-outline-danger btn-sm" disabled={procesando} onClick={() => quitar(f.id)}>Eliminar</button>}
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
        )}
      </div>
    </section>
  )
}

// ---------- Fig. 19: Generar carné (Encargado, CU-02) ----------

function GenerarCarne() {
  const [eleg, setEleg] = useState(null)
  const [emitido, setEmitido] = useState(null)
  const [msg, setMsg] = useState(null)
  const [idem, setIdem] = useState(nuevaIdemKey)
  const [buscando, setBuscando] = useState(false)
  const [emitiendo, setEmitiendo] = useState(false)

  const elegir = async (t) => {
    setEmitido(null)
    setMsg(null)
    setBuscando(true)
    try {
      setEleg(await api.elegibilidad(t.id))
    } catch (e) {
      setEleg(null)
      setMsg({ type: 'danger', text: `${e.status} ${e.message}` })
    } finally { setBuscando(false) }
  }
  const confirmarFoto = async (fid) => {
    try {
      await api.confirmarFoto(fid, true)
      setEleg(await api.elegibilidad(eleg.titular.id))
      setMsg({ type: 'success', text: 'Fotografía confirmada presencialmente.' })
    } catch (e) { setMsg({ type: 'danger', text: e.message }) }
  }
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
      setMsg({ type: 'danger', text: `${e.status} ${e.code ? `[${e.code}] ` : ''}${e.message}` })
    } finally { setEmitiendo(false) }
  }

  const bloqueos = []
  if (eleg) {
    const { titular, foto, solvencia, multas, carne } = eleg
    if (titular.estado !== 'ACTIVO') bloqueos.push('El titular está inactivo')
    if (!foto) bloqueos.push('El titular no tiene fotografía')
    else if (foto.estado !== 'CONFIRMADA') bloqueos.push('La fotografía no está confirmada. Requiere atención presencial')
    if (!solvencia?.disponible) bloqueos.push('Colecturía no responde. No se presume solvencia')
    else if (!solvencia.solvente) bloqueos.push('Deuda pendiente en Colecturía')
    if (!multas?.disponible) bloqueos.push('Biblioteca no responde. No se presume solvencia')
    else if (!multas.solvente) bloqueos.push('Multas pendientes en Biblioteca')
    if (eleg.derecho_carne.tramite === 'EMISION' && carne?.estado === 'EMITIDO')
      bloqueos.push('El titular ya tiene un carné emitido')
  }

  const pasoActual = emitido ? 3 : eleg ? bloqueos.length ? 1 : 2 : buscando ? 1 : 0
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

        {eleg && !emitido && (
          <div className="row g-4">
            <div className="col-lg-5">
              <h3 className="h6">Titular</h3>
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

              <h3 className="h6">Fotografía</h3>
              {eleg.foto ? (
                <div className="d-flex gap-3 align-items-start flex-wrap">
                  <FotoImg fid={eleg.foto.id} alt="Fotografía del titular" />
                  <div className="small">
                    <StatusBadge value={eleg.foto.estado} />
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
              <h3 className="h6">Solvencias y requisitos</h3>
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

              <h3 className="h6 mt-4">Vista previa del carné</h3>
              {previsualizacion ? (
                <div>
                  <CarnetCard carne={previsualizacion} />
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

        {emitido && (
          <div className="mt-3">
            <InlineNotice type="success">Carné <code>{emitido.codigo}</code> emitido correctamente.</InlineNotice>
            <div className="d-flex gap-3 align-items-start flex-wrap">
              <CarnetCard carne={emitido} />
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

// ---------- Fig. 23: Emitir carta de egresado (Encargado, CU-05) ----------

function EmitirCarta() {
  const [eleg, setEleg] = useState(null)
  const [emitida, setEmitida] = useState(null)
  const [msg, setMsg] = useState('')
  const [idem, setIdem] = useState(nuevaIdemKey)

  const elegir = async (t) => {
    setEmitida(null); setMsg('')
    try { setEleg(await api.elegibilidad(t.id)) }
    catch (e) { setMsg(`${e.status} ${e.message}`) }
  }
  const emitir = async () => {
    try {
      const c = await api.emitirCarta({ titular_id: eleg.titular.id, idempotency_key: idem })
      setEmitida(c); setIdem(nuevaIdemKey())
      setEleg(await api.elegibilidad(eleg.titular.id))
    } catch (e) { setMsg(`${e.status} ${e.code ? `[${e.code}] ` : ''}${e.message}`) }
  }

  const requisitos = []
  if (eleg) {
    const { titular, datos_academicos: d, solvencia, multas, carta } = eleg
    const activo = titular.estado === 'ACTIVO'
    const egresado = d?.calidad === 'EGRESADO'
    const finalizada = d?.carrera_finalizada === true
    const cumOk = d?.cum != null && d.cum >= 7.0 && d.cum <= 10.0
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
  const puede = eleg && requisitos.every((r) => r.ok)

  return (
    <section className="panel-section"><div className="panel-body">
      <PanelHeader
        title="Emitir carta de egresado"
        description="El sistema verifica calidad EGRESADO, carrera finalizada, CUM mínimo y solvencias antes de emitir."
      />
      {!eleg && !emitida && (
        <>
          <ProcessSteps steps={['Buscar titular', 'Validar requisitos', 'Emitir documento']} current={eleg ? 1 : 0} />
          <SelectorTitular onElegir={elegir} />
        </>
      )}
      <InlineNotice type="info">{msg}</InlineNotice>
      {eleg && (
        <div>
          <h3 className="h6">{eleg.titular.nombre_completo} <code className="small">{eleg.titular.identificador}</code></h3>
          <ul className="list-group list-group-flush small mb-3" style={{ maxWidth: 580 }}>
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
      )}
      {emitida && (
        <InlineNotice type="success" className="mt-3">
          <h3 className="h6">Carta emitida: <code>{emitida.numero}</code></h3>
          <p className="small mb-2">Calidad: {emitida.calidad_al_emitir} · CUM: {emitida.cum_al_emitir} · {emitida.fecha_emision?.slice(0, 10)}</p>
          <a className="btn btn-primary btn-sm" target="_blank" rel="noreferrer"
             href={api.cartaDocumento(emitida.numero)}>Ver documento</a>
          <button className="btn btn-outline-secondary btn-sm ms-2"
                  onClick={() => { setEmitida(null); setEleg(null) }}>Nueva carta</button>
        </InlineNotice>
      )}
    </div></section>
  )
}

// ---------- Fig. 20: Gestionar datos personales (CU-03) ----------

function StaffTitulares({ rol }) {
  const [items, setItems] = useState(null)
  const [cargando, setCargando] = useState(true)
  const [q, setQ] = useState('')
  const [msg, setMsg] = useState('')
  const [editando, setEditando] = useState(null)
  const [pagina, setPagina] = useState(0)
  const [nuevo, setNuevo] = useState({ identificador: '', tipo: 'ESTUDIANTE', nombre_completo: '',
    facultad_codigo: 'FIA', tipo_carta: 'ORDINARIA', carta_referencia: '' })
  const cargar = useCallback(() => {
    setCargando(true)
    api.titulares({ q, tamano: 50 })
      .then((d) => setItems(d.items))
      .catch((e) => setMsg(e.message))
      .finally(() => setCargando(false))
  }, [q])
  useEffect(cargar, [cargar])
  useEffect(() => setPagina(0), [q])
  const crear = async () => {
    try { await api.crearTitular(nuevo); setMsg('Titular creado'); cargar() }
    catch (e) { setMsg(e.message) }
  }
  const inactivar = async (id) => {
    try { await api.inactivarTitular(id); setMsg('Titular inactivado'); cargar() }
    catch (e) { setMsg(e.message) }
  }
  const abrirEdicion = async (t) => {
    try {
      const e = await api.elegibilidad(t.id)
      setEditando({
        titular: e.titular,
        form: {
          nombre_completo: e.titular.nombre_completo, telefono: e.titular.telefono ?? '',
          correo: e.titular.correo ?? '', direccion: e.titular.direccion ?? '',
          facultad_codigo: e.titular.facultad_codigo, escuela_codigo: e.titular.escuela_codigo ?? '',
          carrera_codigo: e.titular.carrera_codigo ?? '',
        },
        acad: e.datos_academicos ? {
          calidad: e.datos_academicos.calidad,
          cum: e.datos_academicos.cum ?? '',
          carrera_finalizada: e.datos_academicos.carrera_finalizada ?? false,
          cuota_mensual: e.datos_academicos.cuota_mensual ?? '',
        } : null,
      })
    } catch (e) { setMsg(e.message) }
  }
  const guardar = async () => {
    const { titular, form, acad } = editando
    try {
      await api.editarTitular(titular.id, Object.fromEntries(
        Object.entries(form).filter(([, v]) => v !== '' && v != null)))
      if (titular.tipo === 'ESTUDIANTE' && acad) {
        const body = {}
        if (acad.calidad) body.calidad = acad.calidad
        if (acad.cum !== '') body.cum = parseFloat(acad.cum)
        if (acad.carrera_finalizada != null) body.carrera_finalizada = acad.carrera_finalizada
        if (acad.cuota_mensual !== '') body.cuota_mensual = parseFloat(acad.cuota_mensual)
        if (Object.keys(body).length) await api.editarDatosAcademicos(titular.id, body)
      }
      setEditando(null); setMsg('Datos guardados'); cargar()
    } catch (e) { setMsg(`${e.status} ${e.message}`) }
  }
  const lista = items || []
  const porPagina = 15
  const totalPaginas = Math.max(1, Math.ceil(lista.length / porPagina))
  const paginaActual = Math.min(pagina, totalPaginas - 1)
  const listaPagina = lista.slice(paginaActual * porPagina, (paginaActual + 1) * porPagina)
  return (
    <div className="card"><div className="card-body">
      <h2 className="h5">Gestionar datos personales</h2>
      <div className="mb-3" style={{ maxWidth: 460 }}>
        <label className="form-label small" htmlFor="buscar-titulares">Buscar titular</label>
        <input id="buscar-titulares" className="form-control" placeholder="Identificador o nombre" value={q} onChange={(e) => setQ(e.target.value)} />
        <div className="form-text">La tabla se actualiza al escribir.</div>
      </div>
      {msg && <div className="alert alert-info small py-2">{msg}</div>}
      {items === null ? <LoadingBlock label="Cargando titulares" lines={4} /> : (
      <div className="table-responsive">
        <table className="table table-sm align-middle table-mobile-stack">
          <thead><tr><th className="d-none d-md-table-cell">ID</th><th>Identificador</th><th>Nombre</th><th className="d-none d-lg-table-cell">Tipo</th><th>Estado</th><th /></tr></thead>
          <tbody>
            {listaPagina.map((t) => (
              <tr key={t.id}>
                <td className="d-none d-md-table-cell" data-label="ID">{t.id}</td><td data-label="Identificador"><code>{t.identificador}</code></td><td data-label="Nombre">{t.nombre_completo}</td>
                <td className="d-none d-lg-table-cell" data-label="Tipo">{t.tipo}</td>
                <td data-label="Estado"><StatusBadge value={t.estado} /></td>
                <td className="text-nowrap actions-cell">
                  <button className="btn btn-outline-primary btn-sm me-1" onClick={() => abrirEdicion(t)}>Editar</button>
                  {t.estado === 'ACTIVO' && rol !== 'USUARIO' &&
                    <button className="btn btn-outline-danger btn-sm" onClick={() => inactivar(t.id)}>Inactivar</button>}
                </td>
              </tr>
            ))}
            {!items.length && <tr><td colSpan="6" className="text-muted text-center py-3">Sin resultados</td></tr>}
          </tbody>
        </table>
        <PaginationControls pagina={paginaActual} total={lista.length} porPagina={porPagina} onChange={setPagina} />
      </div>
      )}
      {cargando && items !== null && <p className="small text-muted mt-2" role="status">Actualizando resultados...</p>}
      {editando && (
        <div className="border rounded p-3 mb-3" style={{ background: 'var(--md-surface-high)' }}>
          <h3 className="h6">Editar: {editando.titular.nombre_completo} <code className="small">{editando.titular.identificador}</code></h3>
          <div className="row g-2">
            <div className="col-md-6"><label className="small">Nombre completo</label>
              <input className="form-control form-control-sm" aria-label="Nombre completo" value={editando.form.nombre_completo}
                     onChange={(e) => setEditando({ ...editando, form: { ...editando.form, nombre_completo: e.target.value } })} /></div>
            <div className="col-md-3"><label className="small">Teléfono</label>
              <input className="form-control form-control-sm" aria-label="Teléfono" value={editando.form.telefono}
                     onChange={(e) => setEditando({ ...editando, form: { ...editando.form, telefono: e.target.value } })} /></div>
            <div className="col-md-3"><label className="small">Correo</label>
              <input className="form-control form-control-sm" aria-label="Correo" value={editando.form.correo}
                     onChange={(e) => setEditando({ ...editando, form: { ...editando.form, correo: e.target.value } })} /></div>
            <div className="col-md-6"><label className="small">Dirección</label>
              <input className="form-control form-control-sm" aria-label="Dirección" value={editando.form.direccion}
                     onChange={(e) => setEditando({ ...editando, form: { ...editando.form, direccion: e.target.value } })} /></div>
            <div className="col-md-2"><label className="small">Facultad</label>
              <select className="form-select form-select-sm" aria-label="Facultad" value={editando.form.facultad_codigo}
                      onChange={(e) => setEditando({ ...editando, form: { ...editando.form, facultad_codigo: e.target.value } })}>
                {['FIA', 'FCA', 'FCAH'].map((f) => <option key={f}>{f}</option>)}</select></div>
            <div className="col-md-2"><label className="small">Escuela</label>
              <input className="form-control form-control-sm" aria-label="Escuela" value={editando.form.escuela_codigo}
                     onChange={(e) => setEditando({ ...editando, form: { ...editando.form, escuela_codigo: e.target.value } })} /></div>
            <div className="col-md-2"><label className="small">Carrera</label>
              <input className="form-control form-control-sm" aria-label="Carrera" value={editando.form.carrera_codigo}
                     onChange={(e) => setEditando({ ...editando, form: { ...editando.form, carrera_codigo: e.target.value } })} /></div>
          </div>
          {editando.titular.tipo === 'ESTUDIANTE' && editando.acad && (
            <>
              <h4 className="h6 mt-3">Datos académicos</h4>
              <div className="row g-2">
                <div className="col-md-3"><label className="small">Calidad</label>
                  <select className="form-select form-select-sm" aria-label="Calidad académica" value={editando.acad.calidad}
                          onChange={(e) => setEditando({ ...editando, acad: { ...editando.acad, calidad: e.target.value } })}>
                    {['ESTUDIANTE', 'EGRESADO', 'GRADUADO'].map((c) => <option key={c}>{c}</option>)}</select></div>
                <div className="col-md-2"><label className="small">CUM (0 a 10)</label>
                  <input className="form-control form-control-sm" aria-label="CUM" type="number" step="0.1" min="0" max="10"
                         value={editando.acad.cum}
                         onChange={(e) => setEditando({ ...editando, acad: { ...editando.acad, cum: e.target.value } })} /></div>
                <div className="col-md-3 d-flex align-items-end">
                  <div className="form-check">
                    <input className="form-check-input" type="checkbox" id="fin-carrera"
                           checked={!!editando.acad.carrera_finalizada}
                           onChange={(e) => setEditando({ ...editando, acad: { ...editando.acad, carrera_finalizada: e.target.checked } })} />
                    <label className="form-check-label small" htmlFor="fin-carrera">Carrera finalizada</label>
                  </div></div>
                <div className="col-md-2"><label className="small">Cuota mensual $</label>
                  <input className="form-control form-control-sm" aria-label="Cuota mensual" type="number" step="0.01" min="0"
                         value={editando.acad.cuota_mensual}
                         onChange={(e) => setEditando({ ...editando, acad: { ...editando.acad, cuota_mensual: e.target.value } })} /></div>
              </div>
            </>
          )}
          <div className="mt-3 d-flex gap-2">
            <button className="btn btn-primary btn-sm" onClick={guardar}>Guardar</button>
            <button className="btn btn-outline-secondary btn-sm" onClick={() => setEditando(null)}>Cancelar</button>
          </div>
        </div>
      )}
      {rol !== 'USUARIO' && (
        <details className="mt-3"><summary className="small">Nuevo titular</summary>
          <div className="row g-2 mt-1">
            <div className="col-md-3"><input className="form-control form-control-sm" aria-label="Identificador del nuevo titular" placeholder="Identificador" value={nuevo.identificador} onChange={(e) => setNuevo({ ...nuevo, identificador: e.target.value })} /></div>
            <div className="col-md-2"><select className="form-select form-select-sm" aria-label="Tipo de nuevo titular" value={nuevo.tipo} onChange={(e) => setNuevo({ ...nuevo, tipo: e.target.value })}>
              {['ESTUDIANTE', 'DOCENTE', 'EMPLEADO'].map((t) => <option key={t}>{t}</option>)}</select></div>
            <div className="col-md-4"><input className="form-control form-control-sm" aria-label="Nombre completo del nuevo titular" placeholder="Nombre completo" value={nuevo.nombre_completo} onChange={(e) => setNuevo({ ...nuevo, nombre_completo: e.target.value })} /></div>
            <div className="col-md-3"><input className="form-control form-control-sm" aria-label="Facultad del nuevo titular" placeholder="Facultad (ej. FIA)" value={nuevo.facultad_codigo} onChange={(e) => setNuevo({ ...nuevo, facultad_codigo: e.target.value })} /></div>
            <div className="col-md-4"><input className="form-control form-control-sm" aria-label="Carta de referencia" placeholder="Carta referencia" value={nuevo.carta_referencia} onChange={(e) => setNuevo({ ...nuevo, carta_referencia: e.target.value })} /></div>
            <div className="col-md-2"><button className="btn btn-primary btn-sm" onClick={crear}>Crear</button></div>
          </div>
        </details>
      )}
    </div></div>
  )
}

// ---------- Admin: Entorno y Bitácora (INT-15/17) ----------

function Entorno() {
  const [entorno, setEntorno] = useState(null)
  useEffect(() => { api.entorno().then(setEntorno).catch(() => {}) }, [])
  return (
    <section className="panel-section"><div className="panel-body">
      <PanelHeader title="Entorno" description="Configuración efectiva del nodo que respondió. Vista restringida a administradores." />
      {entorno ? <pre className="small mb-0 p-3 rounded" style={{ background: 'var(--md-surface-high)', overflow: 'auto', maxHeight: 520 }}>{JSON.stringify(entorno, null, 2)}</pre>
        : <LoadingBlock label="Consultando entorno" lines={3} />}
    </div></section>
  )
}

const EVENTOS_BITACORA = ['SESION_INICIADA', 'SESION_CREADA', 'CARNE_EMITIDO', 'CARTA_EMITIDA',
  'FOTO_CARGADA', 'FOTO_CONFIRMADA', 'TITULAR_CREADO', 'TITULAR_EDITADO', 'TITULAR_INACTIVADO',
  'CITA_RESERVADA', 'CITA_CANCELADA', 'DATOS_ACADEMICOS_EDITADOS']

function Bitacora() {
  const [bit, setBit] = useState(undefined)
  const [evento, setEvento] = useState('')
  const [total, setTotal] = useState(0)
  const [error, setError] = useState('')
  useEffect(() => {
    setBit(undefined)
    setError('')
    api.bitacora({ tamano: 50, evento: evento || undefined })
      .then((d) => { setBit(d.items); setTotal(d.total) })
      .catch((e) => { setBit([]); setError(e.message) })
  }, [evento])
  const tonoEvento = (ev) => ev?.includes('ERROR') || ev?.includes('FALL') ? 'danger'
    : ev?.includes('EMIT') || ev?.includes('CREAD') || ev?.includes('CONFIRM') ? 'success'
    : 'info'
  const actorTxt = (b) => b.actor_cuenta_id ? `cuenta #${b.actor_cuenta_id}`
    : b.actor_servicio_id ? `servicio #${b.actor_servicio_id}`
    : b.actor_sistema || 'sistema'
  return (
    <section className="panel-section">
      <PanelHeader
        title="Bitácora de auditoría"
        description="Eventos administrativos y operativos registrados por el sistema."
        actions={
          <div>
            <label className="form-label small mb-1" htmlFor="filtro-evento-bitacora">Filtrar evento</label>
            <select id="filtro-evento-bitacora" className="form-select form-select-sm" style={{ minWidth: 230 }}
                    value={evento} onChange={(e) => setEvento(e.target.value)}>
              <option value="">Todos los eventos</option>
              {EVENTOS_BITACORA.map((ev) => <option key={ev} value={ev}>{ev}</option>)}
            </select>
          </div>
        }
      />
      <div className="panel-body">
        <div className="d-flex justify-content-between align-items-center gap-2 flex-wrap mb-3">
          <p className="small text-muted mb-0">{total.toLocaleString('es')} eventos registrados</p>
          {evento && <StatusBadge value="Filtro activo" tone="info" />}
        </div>
        <InlineNotice type="danger">{error}</InlineNotice>
        {bit === undefined ? <LoadingBlock label="Cargando bitácora" lines={5} /> : (
          <>
            {!!bit.length && (
              <div className="table-responsive">
                <table className="table table-sm align-middle">
                  <thead><tr><th>Evento</th><th>Resultado</th><th>Entidad</th><th>Actor</th><th>Fecha</th><th>Request</th></tr></thead>
                  <tbody>
                    {bit.map((b) => (
                      <tr key={b.id}>
                        <td><StatusBadge value={b.evento} tone={tonoEvento(b.evento)} /></td>
                        <td>{b.resultado}</td>
                        <td>{b.entidad} {b.entidad_id}</td>
                        <td>{actorTxt(b)}</td>
                        <td className="small text-muted">{b.creado_en?.slice(0, 19).replace('T', ' ')}</td>
                        <td><code>{b.request_id?.slice(0, 8)}</code></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            {!bit.length && <EmptyState title="Sin eventos">No hay registros para el filtro seleccionado.</EmptyState>}
          </>
        )}
      </div>
    </section>
  )
}

// ============================================================
// Shell: app bar + navegación con historial (botón volver)
// ============================================================

const VISTAS_BASE = [
  ['inicio', 'Inicio'], ['expediente', 'Mi expediente'], ['foto', 'Mi foto'],
  ['carne', 'Mi carné'], ['citas', 'Citas'], ['carta', 'Carta egresado'],
]
const VISTAS_STAFF = [
  ['titulares', 'Titulares'], ['fotos-staff', 'Gestionar foto'],
  ['generar', 'Generar carné'], ['carta-staff', 'Emitir carta'],
]
const VISTAS_ADMIN = [['entorno', 'Entorno'], ['bitacora', 'Bitácora']]

const TITULOS = Object.fromEntries(
  [...VISTAS_BASE, ...VISTAS_STAFF, ...VISTAS_ADMIN].map(([k, v]) => [k, v]))

export default function App() {
  const [sesion, setSesion] = useState(null)
  const [vista, setVista] = useState('inicio')
  const [pila, setPila] = useState([])        // historial para el botón volver
  const [err, setErr] = useState('')
  const [tema, setTema] = useState(() => {
    try { return localStorage.getItem('tpi115-theme') === 'light' ? 'light' : 'dark' }
    catch { return 'dark' }
  })
  const cargada = useRef(false)

  const boot = useCallback(async () => {
    if (cargada.current) return
    cargada.current = true
    const params = new URLSearchParams(location.search)
    const code = params.get('code')
    if (code) {
      history.replaceState({}, '', location.pathname)
      try {
        await api.crearSesion(code, sessionStorage.getItem('pkce_verifier') || 'dev-verifier')
      } catch (e) { setErr(`${e.status} ${e.message}`) }
    }
    try {
      setSesion(await api.sesionActual())
    } catch {
      setSesion(null)
    }
  }, [])

  useEffect(() => { boot() }, [boot])

  useEffect(() => {
    document.documentElement.dataset.theme = tema
    document.documentElement.dataset.bsTheme = tema
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', tema === 'light' ? '#f3f6f9' : '#101418')
    try { localStorage.setItem('tpi115-theme', tema) } catch {}
  }, [tema])

  const login = async (code, verifier) => {
    const res = await api.crearSesion(code, verifier)
    const actual = await api.sesionActual()
    setSesion({ ...actual, rol: res.rol })
    setVista('inicio'); setPila([]); setErr('')
  }

  const logout = async () => {
    await api.cerrarSesion().catch(() => {})
    setSesion(null); setVista('inicio'); setPila([])
  }

  const ir = (v) => {
    if (v === vista) return
    setPila((p) => [...p, vista])
    setVista(v)
    window.scrollTo({ top: 0 })
  }
  const volver = () => {
    if (!pila.length) return
    const prev = pila[pila.length - 1]
    setPila(pila.slice(0, -1))
    setVista(prev)
    window.scrollTo({ top: 0 })
  }

  if (!sesion) {
    return (<>
      <Login onLogin={login} />
      {err && <p className="text-center text-danger small">{err}</p>}
    </>)
  }

  const esStaff = ['ENCARGADO', 'ADMINISTRADOR'].includes(sesion.rol)
  const esAdmin = sesion.rol === 'ADMINISTRADOR'
  const tieneTitular = !!sesion.titular_id
  const vistas = [
    ...VISTAS_BASE.filter(([k]) => k === 'inicio' || tieneTitular),
    ...(esStaff ? VISTAS_STAFF : []),
    ...(esAdmin ? VISTAS_ADMIN : []),
  ]

  const renderVista = () => {
    switch (vista) {
      case 'inicio': return <Dashboard sesion={sesion} />
      case 'expediente': return <Expediente sesion={sesion} />
      case 'foto': return <Fotos sesion={sesion} />
      case 'carne': return <Carne sesion={sesion} />
      case 'citas': return <Citas />
      case 'carta': return <Carta sesion={sesion} />
      case 'titulares': return <StaffTitulares rol={sesion.rol} />
      case 'fotos-staff': return <GestionarFotos />
      case 'generar': return <GenerarCarne />
      case 'carta-staff': return <EmitirCarta />
      case 'entorno': return <Entorno />
      case 'bitacora': return <Bitacora />
      default: return <Dashboard sesion={sesion} />
    }
  }

  return (
    <div className="min-vh-100 d-flex flex-column">
      <a href="#contenido" className="visually-hidden-focusable">Saltar al contenido principal</a>
      <nav className="appbar" aria-label="Navegación principal">
        <div className="container d-flex align-items-center gap-3 py-2">
          <button type="button" className="btn-back" onClick={volver} disabled={!pila.length} aria-label="Volver a la vista anterior">
            Volver
          </button>
          <div className="flex-grow-1" style={{ minWidth: 0 }}>
            <div className="fw-semibold text-truncate">{TITULOS[vista] || 'Carné Institucional'}</div>
            <div className="text-muted" style={{ fontSize: 11 }}>Universidad Experimental · TPI115</div>
          </div>
          <button
            type="button"
            className="btn btn-outline-secondary btn-sm theme-toggle"
            aria-label={tema === 'dark' ? 'Cambiar a tema claro' : 'Cambiar a tema oscuro'}
            aria-pressed={tema === 'light'}
            onClick={() => setTema(tema === 'dark' ? 'light' : 'dark')}
          >{tema === 'dark' ? 'Claro' : 'Oscuro'}</button>
          <span className={`rol-chip rol-${sesion.rol}`}>{ROL_LABEL[sesion.rol] || sesion.rol}</span>
          <button type="button" className="btn btn-outline-danger btn-sm" onClick={logout}>Salir</button>
        </div>
        <div className="container nav-scroll pb-2">
          <ul className="nav nav-pills flex-nowrap">
            {vistas.map(([k, label]) => (
              <li className="nav-item" key={k}>
                <button type="button" className={`nav-link ${vista === k ? 'active' : ''}`} aria-current={vista === k ? 'page' : undefined} onClick={() => ir(k)}>{label}</button>
              </li>
            ))}
          </ul>
        </div>
      </nav>

      <main id="contenido" className="container flex-grow-1 py-4" style={{ maxWidth: 1120 }}>
        <ErrorBoundary key={vista}>{renderVista()}</ErrorBoundary>
      </main>

      <footer className="text-center text-muted small py-3" style={{ borderTop: '1px solid var(--md-divider)' }}>
        TPI115, sesión compartida en Redis, {API_BASE}
      </footer>
    </div>
  )
}
