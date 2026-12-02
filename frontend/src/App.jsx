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
            <div className="display-6 mb-1" style={{ color: 'var(--md-primary)' }}>🎓</div>
            <h1 className="h4 mb-1">Carné Institucional</h1>
            <p className="text-muted small mb-0">Universidad Experimental — TPI115</p>
          </div>
          {IDP_AUTH ? (
            <a className="btn btn-primary w-100" href={
              `${IDP_AUTH}?client_id=${IDP_CLIENT}&redirect_uri=${encodeURIComponent(IDP_REDIRECT)}&response_type=code&scope=openid profile&code_challenge_method=S256`
            }>Ingresar con la cuenta institucional</a>
          ) : (
            <form onSubmit={entrar}>
              <label className="form-label small">Identificador (modo desarrollo)</label>
              <input className="form-control mb-2" value={code} onChange={(e) => setCode(e.target.value)}
                placeholder="ST24001" required autoFocus />
              <label className="form-label small">code_verifier</label>
              <input className="form-control mb-3" value={verifier} onChange={(e) => setVerifier(e.target.value)}
                placeholder="(opcional en dev)" />
              <button className="btn btn-primary w-100" disabled={busy}>
                {busy ? 'Canjeando…' : 'Canjear código'}
              </button>
              <p className="text-muted small mt-3 mb-0">
                Pruebas: <code>estudiante_test</code>, <code>encargado_test</code>, <code>admin_test</code>
                {' '}o cualquier identificador (ST24001, EG24069…).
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
  return (
    <div>
      <div className="mb-4">
        <h2 className="h4 mb-1">Hola, {exp?.nombre_completo?.split(' ')[0] || sesion.sub}</h2>
        <p className="text-muted mb-0">
          <span className={`rol-chip rol-${sesion.rol}`}>{ROL_LABEL[sesion.rol] || sesion.rol}</span>
          {exp && <> · <code>{exp.identificador}</code> · {exp.tipo}</>}
        </p>
      </div>
      <div className="row g-3">
        {sesion.titular_id && (<>
          <div className="col-md-4"><div className="dashcard">
            <div className="d-flex justify-content-between align-items-start">
              <div><div className="text-muted small">Carné</div>
                <div className="fs-5 fw-semibold">
                  {carne === undefined ? '…' : carne ? carne.codigo : 'Sin emitir'}
                </div>
                <div className="small text-muted">
                  {carne ? `${carne.estado} · vence ${carne.fecha_vencimiento}` : 'Acude a la unidad para generarlo'}
                </div>
              </div>
              <span className="ico" style={{ color: 'var(--md-primary)' }}>🪪</span>
            </div>
          </div></div>
          <div className="col-md-4"><div className="dashcard">
            <div className="d-flex justify-content-between align-items-start">
              <div><div className="text-muted small">Próxima cita</div>
                <div className="fs-5 fw-semibold">{proxima ? <code>{proxima.comprobante}</code> : 'Ninguna'}</div>
                <div className="small text-muted">{proxima ? `Franja #${proxima.franja_id} · ${proxima.estado}` : 'Agenda en la pestaña Citas'}</div>
              </div>
              <span className="ico" style={{ color: 'var(--md-teal)' }}>📅</span>
            </div>
          </div></div>
          <div className="col-md-4"><div className="dashcard">
            <div className="d-flex justify-content-between align-items-start">
              <div><div className="text-muted small">Calidad académica</div>
                <div className="fs-5 fw-semibold">{exp?.datos_academicos?.calidad || '—'}</div>
                <div className="small text-muted">
                  {exp?.datos_academicos?.cum != null ? `CUM ${exp.datos_academicos.cum}` : 'Sin datos académicos'}
                </div>
              </div>
              <span className="ico" style={{ color: 'var(--md-purple)' }}>🎓</span>
            </div>
          </div></div>
        </>)}
        {esStaff && (<>
          <div className="col-md-4"><div className="dashcard">
            <div className="d-flex justify-content-between align-items-start">
              <div><div className="text-muted small">Fotos por confirmar</div>
                <div className="fs-5 fw-semibold">{pendientes === null ? '…' : pendientes}</div>
                <div className="small text-muted">Atención presencial pendiente</div>
              </div>
              <span className="ico" style={{ color: 'var(--md-warning)' }}>📷</span>
            </div>
          </div></div>
          <div className="col-md-4"><div className="dashcard">
            <div className="d-flex justify-content-between align-items-start">
              <div><div className="text-muted small">Trámites</div>
                <div className="fs-6 fw-semibold">Carnés · Cartas · Titulares</div>
                <div className="small text-muted">Desde las pestañas de staff</div>
              </div>
              <span className="ico" style={{ color: 'var(--md-success)' }}>🛠️</span>
            </div>
          </div></div>
        </>)}
        {sesion.rol === 'ADMINISTRADOR' && (<>
          <div className="col-md-4"><div className="dashcard">
            <div className="d-flex justify-content-between align-items-start">
              <div><div className="text-muted small">Administración</div>
                <div className="fs-6 fw-semibold">Entorno · Bitácora</div>
                <div className="small text-muted">Configuración y auditoría</div>
              </div>
              <span className="ico" style={{ color: 'var(--md-indigo)' }}>⚙️</span>
            </div>
          </div></div>
        </>)}
      </div>
    </div>
  )
}

function Expediente({ sesion }) {
  const [exp, setExp] = useState(null)
  const [form, setForm] = useState({ telefono: '', correo: '', direccion: '' })
  const [msg, setMsg] = useState('')
  // OJO: useEffect no debe recibir una función que retorne Promise — React la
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
  const fila = (k, v) => (<><dt className="col-sm-3">{k}</dt><dd className="col-sm-9">{v ?? '—'}</dd></>)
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
          {fila('CUM', exp.datos_academicos.cum ?? '—')}
          {fila('Carrera', exp.datos_academicos.carrera_finalizada ? 'Finalizada' : 'En curso')}
          {fila('Cuota mensual', exp.datos_academicos.cuota_mensual != null ? `$${exp.datos_academicos.cuota_mensual}` : '—')}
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
  const [fotos, setFotos] = useState([])
  const [msg, setMsg] = useState('')
  const [vista, setVista] = useState(null)   // fid en grande
  const inputRef = useRef()
  const tid = sesion.titular_id
  const cargar = useCallback(() => {
    if (tid) api.fotos(tid).then((d) => setFotos(d.items)).catch((e) => setMsg(e.message))
  }, [tid])
  useEffect(cargar, [cargar])
  const subir = async (e) => {
    const f = e.target.files?.[0]; if (!f) return
    try { await api.subirFoto(tid, f); setMsg('Foto cargada — pendiente de confirmación presencial'); cargar() }
    catch (e2) { setMsg(e2.message) }
    e.target.value = ''
  }
  const confirmar = async (fid) => {
    try { await api.confirmarFoto(fid, true); setMsg('Foto confirmada'); cargar() }
    catch (e) { setMsg(e.message) }
  }
  const eliminar = async (fid) => {
    try { await api.eliminarFoto(fid); setMsg('Foto eliminada'); cargar() }
    catch (e) { setMsg(e.message) }
  }
  const esStaff = ['ENCARGADO', 'ADMINISTRADOR'].includes(sesion.rol)
  const pendientes = fotos.filter((f) => f.estado === 'CARGADA')
  return (
    <div className="card"><div className="card-body">
      <div className="d-flex justify-content-between align-items-center flex-wrap gap-2">
        <h2 className="h5 mb-0">Mi fotografía</h2>
        {tid && (
          <>
            <input ref={inputRef} type="file" accept="image/jpeg,image/png" className="d-none" onChange={subir} />
            <button className="btn btn-outline-primary btn-sm" onClick={() => inputRef.current.click()}>Subir foto (JPG/PNG ≤ 5 MB)</button>
          </>
        )}
      </div>
      {msg && <p className="small text-muted mt-2 mb-0">{msg}</p>}
      {!tid && <p className="text-muted small mt-2 mb-0">La cuenta no tiene titular asociado.</p>}
      {!!pendientes.length && (
        <div className="alert alert-warning small py-2 mt-2 mb-0">
          {pendientes.length} foto(s) pendiente(s): se confirman en la unidad (atención presencial).
        </div>
      )}
      <div className="row g-3 mt-1">
        {fotos.map((f) => (
          <div className="col-auto" key={f.id}>
            <div className="foto-frame" style={{ cursor: 'pointer' }} onClick={() => setVista(vista === f.id ? null : f.id)}>
              <FotoImg fid={f.id} alt={`foto ${f.id}`} />
            </div>
            <div className="small mt-1 text-center">
              <span className={`badge ${f.estado === 'CONFIRMADA' ? 'text-bg-success' : f.estado === 'CARGADA' ? 'text-bg-warning' : 'text-bg-secondary'}`}>
                {f.estado}
              </span>
              <div className="text-muted" style={{ fontSize: 11 }}>#{f.id} · {f.formato}</div>
            </div>
            {esStaff && f.estado === 'CARGADA' && (
              <div className="d-flex gap-1 justify-content-center mt-1">
                <button className="btn btn-success btn-sm" onClick={() => confirmar(f.id)}>Confirmar</button>
                <button className="btn btn-outline-danger btn-sm" onClick={() => eliminar(f.id)}>Quitar</button>
              </div>
            )}
          </div>
        ))}
        {!fotos.length && tid && <p className="text-muted small">Sin fotos registradas</p>}
      </div>
      {vista && (
        <div className="mt-3 text-center">
          <FotoImg fid={vista} alt="foto ampliada" />
        </div>
      )}
    </div></div>
  )
}

function Carne({ sesion }) {
  const [carne, setCarne] = useState(null)
  const [err, setErr] = useState('')
  useEffect(() => {
    if (sesion.titular_id) api.carneDeTitular(sesion.titular_id).then(setCarne).catch((e) => {
      if (e.status !== 404) setErr(e.message)
    })
  }, [sesion.titular_id])
  if (err) return <p className="text-danger">{err}</p>
  if (!carne) return (
    <div className="card"><div className="card-body">
      <h2 className="h5">Mi carné</h2>
      <p className="text-muted mb-0">
        {sesion.titular_id ? 'Aún no tienes carné emitido. Acude a la unidad con tu fotografía confirmada.' : 'La cuenta no tiene titular asociado.'}
      </p>
    </div></div>
  )
  return (
    <div className="card"><div className="card-body">
      <h2 className="h5">Mi carné</h2>
      <div className="d-flex gap-3 align-items-start flex-wrap">
        <CarnetCard carne={carne} />
        <div className="d-flex flex-column gap-2">
          <button className="btn btn-primary btn-sm" onClick={() => window.print()}>Imprimir</button>
          <p className="small text-muted mb-0" style={{ maxWidth: 280 }}>
            Emitido {carne.fecha_emision?.slice(0, 10)} · vence {carne.fecha_vencimiento}.
            La verificación pública del QR está en <code>/carnes/{carne.codigo}/verificacion</code>.
          </p>
        </div>
      </div>
    </div></div>
  )
}

function Citas() {
  const [franjas, setFranjas] = useState([])
  const [citas, setCitas] = useState([])
  const [msg, setMsg] = useState('')
  const cargar = useCallback(() => {
    api.franjas().then((d) => setFranjas(d.items)).catch((e) => setMsg(e.message))
    api.misCitas().then((d) => setCitas(d.items)).catch(() => {})
  }, [])
  useEffect(cargar, [cargar])
  const reservar = async (fid) => {
    try { await api.crearCita(fid); setMsg('Cita confirmada'); cargar() }
    catch (e) { setMsg(e.message) }
  }
  const cancelar = async (cid) => {
    try { await api.cancelarCita(cid); setMsg('Cita cancelada'); cargar() }
    catch (e) { setMsg(e.message) }
  }
  const estadoBadge = (s) => s === 'CONFIRMADA' ? 'text-bg-success' : s === 'ATENDIDA' ? 'text-bg-info' : s === 'CANCELADA' ? 'text-bg-secondary' : 'text-bg-warning'
  return (
    <div className="card"><div className="card-body">
      <h2 className="h5">Citas para fotografía</h2>
      <p className="small text-muted">Reserva una franja para tu toma/confirmación presencial de fotografía.</p>
      {msg && <div className="alert alert-info small py-2">{msg}</div>}
      <h3 className="h6">Mis citas</h3>
      <ul className="list-group mb-3">
        {citas.map((c) => (
          <li key={c.id} className="list-group-item d-flex justify-content-between align-items-center">
            <span><code>{c.comprobante}</code> · franja #{c.franja_id}</span>
            <span className="d-flex align-items-center gap-2">
              <span className={`badge ${estadoBadge(c.estado)}`}>{c.estado}</span>
              {c.estado === 'CONFIRMADA' && <button className="btn btn-outline-danger btn-sm" onClick={() => cancelar(c.id)}>Cancelar</button>}
            </span>
          </li>
        ))}
        {!citas.length && <li className="list-group-item text-muted">Sin citas registradas</li>}
      </ul>
      <h3 className="h6">Franjas disponibles</h3>
      <ul className="list-group">
        {franjas.map((f) => (
          <li key={f.id} className="list-group-item d-flex justify-content-between align-items-center">
            <span>{f.fecha} · {String(f.hora_inicio).slice(0, 5)}–{String(f.hora_fin).slice(0, 5)}</span>
            <span className="d-flex align-items-center gap-2">
              <span className={`badge ${f.disponibles > 0 ? 'text-bg-success' : 'text-bg-danger'}`}>{f.disponibles}/{f.cupo_max} cupos</span>
              <button className="btn btn-primary btn-sm" disabled={f.disponibles <= 0} onClick={() => reservar(f.id)}>Reservar</button>
            </span>
          </li>
        ))}
        {!franjas.length && <li className="list-group-item text-muted">Sin franjas programadas</li>}
      </ul>
    </div></div>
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
      <form className="d-flex gap-2" onSubmit={buscar}>
        <input className="form-control" style={{ maxWidth: 360 }}
               placeholder={placeholder} value={q} onChange={(e) => setQ(e.target.value)} />
        <button className="btn btn-outline-primary">Buscar</button>
      </form>
      {msg && <p className="small text-danger mt-1 mb-0">{msg}</p>}
      {!!items.length && (
        <ul className="list-group list-group-flush small mt-2" style={{ maxWidth: 560 }}>
          {items.map((t) => (
            <li key={t.id} className="list-group-item list-group-item-action py-2"
                onClick={() => { onElegir(t); setItems([]) }}>
              <code>{t.identificador}</code> · {t.nombre_completo} · {t.tipo}
              <span className={`badge ms-2 ${t.estado === 'ACTIVO' ? 'text-bg-success' : 'text-bg-danger'}`}>{t.estado}</span>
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
  const [items, setItems] = useState([])
  const [msg, setMsg] = useState('')
  const [cargando, setCargando] = useState(true)
  const cargar = useCallback(() => {
    setCargando(true)
    api.fotosPendientes().then((d) => setItems(d.items)).catch((e) => setMsg(e.message))
      .finally(() => setCargando(false))
  }, [])
  useEffect(cargar, [cargar])
  const confirmar = async (fid) => {
    try { await api.confirmarFoto(fid, true); setMsg('Foto confirmada'); cargar() }
    catch (e) { setMsg(e.message) }
  }
  const quitar = async (fid) => {
    try { await api.eliminarFoto(fid); setMsg('Foto eliminada'); cargar() }
    catch (e) { setMsg(e.message) }
  }
  return (
    <div className="card"><div className="card-body">
      <div className="d-flex justify-content-between align-items-center flex-wrap gap-2">
        <div>
          <h2 className="h5 mb-0">Gestionar foto</h2>
          <p className="small text-muted mb-0">Cola de fotografías CARGADA pendientes de confirmación presencial.</p>
        </div>
        <button className="btn btn-outline-primary btn-sm" onClick={cargar}>Actualizar</button>
      </div>
      {msg && <div className="alert alert-info small py-2 mt-2 mb-0">{msg}</div>}
      {cargando ? <p className="text-muted small mt-3">Cargando…</p> : (
        <div className="table-responsive mt-3">
          <table className="table table-sm align-middle">
            <thead><tr><th>Foto</th><th>Titular</th><th>Detalles</th><th>Recibida</th><th /></tr></thead>
            <tbody>
              {items.map((f) => (
                <tr key={f.id}>
                  <td><FotoImg fid={f.id} alt={`foto ${f.id}`} /></td>
                  <td><code>{f.identificador}</code><div className="small text-muted">{f.titular}</div></td>
                  <td className="small">
                    {f.formato} · {(f.tamano_bytes / 1024).toFixed(0)} KB · {f.origen}
                    {f.vinculada_a_carne && <div><span className="badge text-bg-warning">Vinculada a carné</span></div>}
                  </td>
                  <td className="small text-muted">{f.creado_en?.slice(0, 16).replace('T', ' ')}</td>
                  <td className="text-nowrap">
                    <button className="btn btn-success btn-sm me-1" onClick={() => confirmar(f.id)}>Confirmar</button>
                    {!f.vinculada_a_carne &&
                      <button className="btn btn-outline-danger btn-sm" onClick={() => quitar(f.id)}>Eliminar</button>}
                  </td>
                </tr>
              ))}
              {!items.length && <tr><td colSpan="5" className="text-muted text-center py-4">No hay fotos pendientes</td></tr>}
            </tbody>
          </table>
        </div>
      )}
    </div></div>
  )
}

// ---------- Fig. 19: Generar carné (Encargado, CU-02) ----------

function GenerarCarne() {
  const [eleg, setEleg] = useState(null)
  const [emitido, setEmitido] = useState(null)
  const [msg, setMsg] = useState('')
  const [idem, setIdem] = useState(nuevaIdemKey)

  const elegir = async (t) => {
    setEmitido(null); setMsg('')
    try { setEleg(await api.elegibilidad(t.id)) }
    catch (e) { setMsg(`${e.status} ${e.message}`) }
  }
  const confirmarFoto = async (fid) => {
    try {
      await api.confirmarFoto(fid, true)
      setEleg(await api.elegibilidad(eleg.titular.id))
      setMsg('Fotografía confirmada presencialmente')
    } catch (e) { setMsg(e.message) }
  }
  const emitir = async () => {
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
    } catch (e) { setMsg(`${e.status} ${e.code ? `[${e.code}] ` : ''}${e.message}`) }
  }

  const bloqueos = []
  if (eleg) {
    const { titular, foto, solvencia, multas, carne } = eleg
    if (titular.estado !== 'ACTIVO') bloqueos.push('El titular está inactivo')
    if (!foto) bloqueos.push('El titular no tiene fotografía')
    else if (foto.estado !== 'CONFIRMADA') bloqueos.push('La fotografía no está confirmada (requiere atención presencial)')
    if (!solvencia?.disponible) bloqueos.push('Colecturía no responde: no se presume solvencia')
    else if (!solvencia.solvente) bloqueos.push('Deuda pendiente en Colecturía')
    if (!multas?.disponible) bloqueos.push('Biblioteca no responde: no se presume solvencia')
    else if (!multas.solvente) bloqueos.push('Multas pendientes en Biblioteca')
    if (eleg.derecho_carne.tramite === 'EMISION' && carne?.estado === 'EMITIDO')
      bloqueos.push('El titular ya tiene un carné emitido')
  }

  return (
    <div className="card"><div className="card-body">
      <h2 className="h5">Generar carné</h2>
      {!eleg && !emitido && (
        <>
          <p className="small text-muted">Busque al titular presente en la unidad. El sistema valida solvencias y fotografía antes de emitir.</p>
          <SelectorTitular onElegir={elegir} />
        </>
      )}
      {msg && <div className="alert alert-info small py-2">{msg}</div>}
      {eleg && (
        <div className="row g-3">
          <div className="col-md-5">
            <h3 className="h6">{eleg.titular.nombre_completo}</h3>
            <p className="small mb-1"><code>{eleg.titular.identificador}</code> · {eleg.titular.tipo} ·
              <span className={`badge ms-1 ${eleg.titular.estado === 'ACTIVO' ? 'text-bg-success' : 'text-bg-danger'}`}>{eleg.titular.estado}</span></p>
            <p className="small text-muted mb-2">
              {eleg.titular.facultad_codigo}{eleg.titular.escuela_codigo ? ` / ${eleg.titular.escuela_codigo}` : ''}
              {eleg.titular.carrera_codigo ? ` / ${eleg.titular.carrera_codigo}` : ''}
            </p>
            {eleg.datos_academicos && (
              <p className="small text-muted mb-2">
                Calidad: {eleg.datos_academicos.calidad}
                {eleg.datos_academicos.cum != null && ` · CUM ${eleg.datos_academicos.cum}`}
                {eleg.datos_academicos.carrera_finalizada != null &&
                  ` · Carrera ${eleg.datos_academicos.carrera_finalizada ? 'finalizada' : 'en curso'}`}
              </p>
            )}
            <h3 className="h6 mt-3">Fotografía</h3>
            {eleg.foto ? (
              <div className="d-flex gap-3 align-items-start">
                <FotoImg fid={eleg.foto.id} />
                <div className="small">
                  <span className={`badge ${eleg.foto.estado === 'CONFIRMADA' ? 'text-bg-success' : 'text-bg-warning'}`}>
                    {eleg.foto.estado}
                  </span>
                  {eleg.foto.estado === 'CARGADA' && (
                    <div className="mt-2">
                      <button className="btn btn-success btn-sm"
                              onClick={() => confirmarFoto(eleg.foto.id)}>
                        Confirmar presencialmente
                      </button>
                    </div>
                  )}
                </div>
              </div>
            ) : <p className="small text-muted">Sin fotografía registrada</p>}
            {eleg.carne && (
              <p className="small text-muted mt-2 mb-0">
                Carné actual: <code>{eleg.carne.codigo}</code> · {eleg.carne.estado}
                {eleg.carne.fecha_vencimiento && ` · vence ${eleg.carne.fecha_vencimiento}`}
              </p>
            )}
          </div>
          <div className="col-md-7">
            <h3 className="h6">Solvencias y requisitos</h3>
            <PanelSolvencias solvencia={eleg.solvencia} multas={eleg.multas} />
            <p className="small mt-2 mb-2">
              Trámite: <strong>{eleg.derecho_carne.tramite === 'EMISION' ? 'Primera emisión' : 'Renovación'}</strong>
              {' '}· Derecho: <strong>${eleg.derecho_carne.monto.toFixed(2)}</strong>
            </p>
            {!!bloqueos.length && (
              <div className="alert alert-warning small py-2">
                <strong>No se puede generar el carné:</strong>
                <ul className="mb-0 mt-1">{bloqueos.map((b) => <li key={b}>{b}</li>)}</ul>
              </div>
            )}
            <div className="d-flex gap-2">
              <button className="btn btn-primary" disabled={!!bloqueos.length} onClick={emitir}>
                Generar carné
              </button>
              <button className="btn btn-outline-secondary"
                      onClick={() => { setEleg(null); setEmitido(null); setMsg('') }}>
                Otro titular
              </button>
            </div>
          </div>
        </div>
      )}
      {emitido && (
        <div className="mt-3">
          <div className="alert alert-success py-2 small">
            Carné <code>{emitido.codigo}</code> emitido correctamente.
          </div>
          <div className="d-flex gap-3 align-items-start flex-wrap">
            <CarnetCard carne={emitido} />
            <div className="d-flex flex-column gap-2">
              <button className="btn btn-primary" onClick={() => window.print()}>
                Imprimir carné
              </button>
              <button className="btn btn-outline-secondary"
                      onClick={() => { setEmitido(null); setEleg(null) }}>Nuevo trámite</button>
            </div>
          </div>
        </div>
      )}
    </div></div>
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
    <div className="card"><div className="card-body">
      <h2 className="h5">Emitir carta de egresado</h2>
      {!eleg && !emitida && (
        <>
          <p className="small text-muted">El sistema verifica calidad EGRESADO, carrera finalizada, CUM ≥ 7.0 y solvencias antes de emitir.</p>
          <SelectorTitular onElegir={elegir} />
        </>
      )}
      {msg && <div className="alert alert-info small py-2">{msg}</div>}
      {eleg && (
        <div>
          <h3 className="h6">{eleg.titular.nombre_completo} <code className="small">{eleg.titular.identificador}</code></h3>
          <ul className="list-group list-group-flush small mb-3" style={{ maxWidth: 580 }}>
            {requisitos.map((r) => (
              <li key={r.texto} className="list-group-item d-flex align-items-center gap-2 py-2 px-0">
                <span style={{ color: r.ok ? 'var(--md-success)' : 'var(--md-danger)' }}>{r.ok ? '✓' : '✗'}</span>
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
        <div className="alert alert-success">
          <h3 className="h6">Carta emitida: <code>{emitida.numero}</code></h3>
          <p className="small mb-2">Calidad: {emitida.calidad_al_emitir} · CUM: {emitida.cum_al_emitir} · {emitida.fecha_emision?.slice(0, 10)}</p>
          <a className="btn btn-primary btn-sm" target="_blank" rel="noreferrer"
             href={api.cartaDocumento(emitida.numero)}>Ver documento</a>
          <button className="btn btn-outline-secondary btn-sm ms-2"
                  onClick={() => { setEmitida(null); setEleg(null) }}>Nueva carta</button>
        </div>
      )}
    </div></div>
  )
}

// ---------- Fig. 20: Gestionar datos personales (CU-03) ----------

function StaffTitulares({ rol }) {
  const [items, setItems] = useState([])
  const [q, setQ] = useState('')
  const [msg, setMsg] = useState('')
  const [editando, setEditando] = useState(null)
  const [nuevo, setNuevo] = useState({ identificador: '', tipo: 'ESTUDIANTE', nombre_completo: '',
    facultad_codigo: 'FIA', tipo_carta: 'ORDINARIA', carta_referencia: '' })
  const cargar = useCallback(() => {
    api.titulares({ q, tamano: 50 }).then((d) => setItems(d.items)).catch((e) => setMsg(e.message))
  }, [q])
  useEffect(cargar, [cargar])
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
  return (
    <div className="card"><div className="card-body">
      <h2 className="h5">Gestionar datos personales</h2>
      <div className="input-group mb-3" style={{ maxWidth: 420 }}>
        <input className="form-control" placeholder="Buscar por identificador o nombre" value={q} onChange={(e) => setQ(e.target.value)} />
      </div>
      {msg && <div className="alert alert-info small py-2">{msg}</div>}
      <div className="table-responsive">
        <table className="table table-sm align-middle">
          <thead><tr><th>ID</th><th>Identificador</th><th>Nombre</th><th>Tipo</th><th>Estado</th><th /></tr></thead>
          <tbody>
            {items.map((t) => (
              <tr key={t.id}>
                <td>{t.id}</td><td><code>{t.identificador}</code></td><td>{t.nombre_completo}</td>
                <td>{t.tipo}</td>
                <td><span className={`badge ${t.estado === 'ACTIVO' ? 'text-bg-success' : 'text-bg-danger'}`}>{t.estado}</span></td>
                <td className="text-nowrap">
                  <button className="btn btn-outline-primary btn-sm me-1" onClick={() => abrirEdicion(t)}>Editar</button>
                  {t.estado === 'ACTIVO' && rol !== 'USUARIO' &&
                    <button className="btn btn-outline-danger btn-sm" onClick={() => inactivar(t.id)}>Inactivar</button>}
                </td>
              </tr>
            ))}
            {!items.length && <tr><td colSpan="6" className="text-muted text-center py-3">Sin resultados</td></tr>}
          </tbody>
        </table>
      </div>
      {editando && (
        <div className="border rounded p-3 mb-3" style={{ background: 'var(--md-surface-high)' }}>
          <h3 className="h6">Editar: {editando.titular.nombre_completo} <code className="small">{editando.titular.identificador}</code></h3>
          <div className="row g-2">
            <div className="col-md-6"><label className="small">Nombre completo</label>
              <input className="form-control form-control-sm" value={editando.form.nombre_completo}
                     onChange={(e) => setEditando({ ...editando, form: { ...editando.form, nombre_completo: e.target.value } })} /></div>
            <div className="col-md-3"><label className="small">Teléfono</label>
              <input className="form-control form-control-sm" value={editando.form.telefono}
                     onChange={(e) => setEditando({ ...editando, form: { ...editando.form, telefono: e.target.value } })} /></div>
            <div className="col-md-3"><label className="small">Correo</label>
              <input className="form-control form-control-sm" value={editando.form.correo}
                     onChange={(e) => setEditando({ ...editando, form: { ...editando.form, correo: e.target.value } })} /></div>
            <div className="col-md-6"><label className="small">Dirección</label>
              <input className="form-control form-control-sm" value={editando.form.direccion}
                     onChange={(e) => setEditando({ ...editando, form: { ...editando.form, direccion: e.target.value } })} /></div>
            <div className="col-md-2"><label className="small">Facultad</label>
              <select className="form-select form-select-sm" value={editando.form.facultad_codigo}
                      onChange={(e) => setEditando({ ...editando, form: { ...editando.form, facultad_codigo: e.target.value } })}>
                {['FIA', 'FCA', 'FCAH'].map((f) => <option key={f}>{f}</option>)}</select></div>
            <div className="col-md-2"><label className="small">Escuela</label>
              <input className="form-control form-control-sm" value={editando.form.escuela_codigo}
                     onChange={(e) => setEditando({ ...editando, form: { ...editando.form, escuela_codigo: e.target.value } })} /></div>
            <div className="col-md-2"><label className="small">Carrera</label>
              <input className="form-control form-control-sm" value={editando.form.carrera_codigo}
                     onChange={(e) => setEditando({ ...editando, form: { ...editando.form, carrera_codigo: e.target.value } })} /></div>
          </div>
          {editando.titular.tipo === 'ESTUDIANTE' && editando.acad && (
            <>
              <h4 className="h6 mt-3">Datos académicos</h4>
              <div className="row g-2">
                <div className="col-md-3"><label className="small">Calidad</label>
                  <select className="form-select form-select-sm" value={editando.acad.calidad}
                          onChange={(e) => setEditando({ ...editando, acad: { ...editando.acad, calidad: e.target.value } })}>
                    {['ESTUDIANTE', 'EGRESADO', 'GRADUADO'].map((c) => <option key={c}>{c}</option>)}</select></div>
                <div className="col-md-2"><label className="small">CUM (0–10)</label>
                  <input className="form-control form-control-sm" type="number" step="0.1" min="0" max="10"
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
                  <input className="form-control form-control-sm" type="number" step="0.01" min="0"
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
            <div className="col-md-3"><input className="form-control form-control-sm" placeholder="Identificador" value={nuevo.identificador} onChange={(e) => setNuevo({ ...nuevo, identificador: e.target.value })} /></div>
            <div className="col-md-2"><select className="form-select form-select-sm" value={nuevo.tipo} onChange={(e) => setNuevo({ ...nuevo, tipo: e.target.value })}>
              {['ESTUDIANTE', 'DOCENTE', 'EMPLEADO'].map((t) => <option key={t}>{t}</option>)}</select></div>
            <div className="col-md-4"><input className="form-control form-control-sm" placeholder="Nombre completo" value={nuevo.nombre_completo} onChange={(e) => setNuevo({ ...nuevo, nombre_completo: e.target.value })} /></div>
            <div className="col-md-3"><input className="form-control form-control-sm" placeholder="Facultad (ej. FIA)" value={nuevo.facultad_codigo} onChange={(e) => setNuevo({ ...nuevo, facultad_codigo: e.target.value })} /></div>
            <div className="col-md-4"><input className="form-control form-control-sm" placeholder="Carta referencia" value={nuevo.carta_referencia} onChange={(e) => setNuevo({ ...nuevo, carta_referencia: e.target.value })} /></div>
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
    <div className="card"><div className="card-body">
      <h2 className="h5">Entorno</h2>
      <p className="small text-muted">Configuración efectiva del nodo que respondió (solo Administrador).</p>
      {entorno ? <pre className="small mb-0 p-3 rounded" style={{ background: 'var(--md-surface-high)', overflow: 'auto' }}>{JSON.stringify(entorno, null, 2)}</pre>
        : <p className="text-muted">—</p>}
    </div></div>
  )
}

const EVENTOS_BITACORA = ['SESION_INICIADA', 'SESION_CREADA', 'CARNE_EMITIDO', 'CARTA_EMITIDA',
  'FOTO_CARGADA', 'FOTO_CONFIRMADA', 'TITULAR_CREADO', 'TITULAR_EDITADO', 'TITULAR_INACTIVADO',
  'CITA_RESERVADA', 'CITA_CANCELADA', 'DATOS_ACADEMICOS_EDITADOS']

function Bitacora() {
  const [bit, setBit] = useState([])
  const [evento, setEvento] = useState('')
  const [total, setTotal] = useState(0)
  useEffect(() => {
    api.bitacora({ tamano: 50, evento: evento || undefined })
      .then((d) => { setBit(d.items); setTotal(d.total) }).catch(() => {})
  }, [evento])
  const colorEvento = (ev) => ev?.includes('ERROR') || ev?.includes('FALL') ? 'text-bg-danger'
    : ev?.includes('EMIT') || ev?.includes('CREAD') || ev?.includes('CONFIRM') ? 'text-bg-success'
    : 'text-bg-info'
  const actorTxt = (b) => b.actor_cuenta_id ? `cuenta #${b.actor_cuenta_id}`
    : b.actor_servicio_id ? `servicio #${b.actor_servicio_id}`
    : b.actor_sistema || 'sistema'
  return (
    <div className="card"><div className="card-body">
      <div className="d-flex justify-content-between align-items-center flex-wrap gap-2">
        <h2 className="h5 mb-0">Bitácora de auditoría</h2>
        <select className="form-select form-select-sm" style={{ maxWidth: 240 }}
                value={evento} onChange={(e) => setEvento(e.target.value)}>
          <option value="">Todos los eventos</option>
          {EVENTOS_BITACORA.map((ev) => <option key={ev} value={ev}>{ev}</option>)}
        </select>
      </div>
      <p className="small text-muted mt-2 mb-0">{total.toLocaleString('es')} eventos registrados</p>
      <ul className="list-unstyled small mt-3 mb-0" style={{ maxHeight: 480, overflow: 'auto' }}>
        {bit.map((b) => (
          <li key={b.id} className="border-bottom py-2">
            <div className="d-flex align-items-center gap-2 flex-wrap">
              <span className={`badge ${colorEvento(b.evento)}`}>{b.evento}</span>
              <span className="text-muted">{b.resultado}</span>
              <span className="text-muted">· {b.entidad} {b.entidad_id}</span>
            </div>
            <div className="text-muted mt-1" style={{ fontSize: 11 }}>
              {b.creado_en?.slice(0, 19).replace('T', ' ')} · {actorTxt(b)} · req {b.request_id?.slice(0, 8)}
            </div>
          </li>
        ))}
        {!bit.length && <li className="text-muted py-3 text-center">Sin eventos</li>}
      </ul>
    </div></div>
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
      <nav className="appbar">
        <div className="container d-flex align-items-center gap-3 py-2">
          {pila.length > 0 ? (
            <button className="btn-back" onClick={volver} title="Volver" aria-label="Volver">←</button>
          ) : (
            <span className="btn-back" style={{ opacity: .35, cursor: 'default' }} aria-hidden>←</span>
          )}
          <div className="flex-grow-1" style={{ minWidth: 0 }}>
            <div className="fw-semibold text-truncate">{TITULOS[vista] || 'Carné Institucional'}</div>
            <div className="text-muted" style={{ fontSize: 11 }}>Universidad Experimental · TPI115</div>
          </div>
          <span className={`rol-chip rol-${sesion.rol}`}>{ROL_LABEL[sesion.rol] || sesion.rol}</span>
          <button className="btn btn-outline-danger btn-sm" onClick={logout}>Salir</button>
        </div>
        <div className="container nav-scroll pb-2">
          <ul className="nav nav-pills flex-nowrap">
            {vistas.map(([k, label]) => (
              <li className="nav-item" key={k}>
                <button className={`nav-link ${vista === k ? 'active' : ''}`} onClick={() => ir(k)}>{label}</button>
              </li>
            ))}
          </ul>
        </div>
      </nav>

      <main className="container flex-grow-1 py-4" style={{ maxWidth: 960 }}>
        <ErrorBoundary key={vista}>{renderVista()}</ErrorBoundary>
      </main>

      <footer className="text-center text-muted small py-3" style={{ borderTop: '1px solid var(--md-divider)' }}>
        TPI115 · sesión compartida en Redis · {API_BASE}
      </footer>
    </div>
  )
}
