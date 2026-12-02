import { useCallback, useEffect, useRef, useState } from 'react'
import { api, ApiError, API_BASE } from './api'

const IDP_AUTH = import.meta.env.VITE_IDP_AUTHORIZE_URL || ''
const IDP_CLIENT = import.meta.env.VITE_IDP_CLIENT_ID || 'carne-pwa'
const IDP_REDIRECT = import.meta.env.VITE_IDP_REDIRECT_URI || `${location.origin}/` 

function Login({ onLogin }) {
  const [code, setCode] = useState('')
  const [verifier, setVerifier] = useState('')
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)

  // PKCE real si hay IdP configurado; si no, modo desarrollo (el "code" es el sub)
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
    <div className="container py-5" style={{ maxWidth: 420 }}>
      <div className="card shadow-sm">
        <div className="card-body">
          <h1 className="h4 mb-1">Carné Institucional</h1>
          <p className="text-muted small">Universidad — TPI115</p>
          {IDP_AUTH ? (
            <a className="btn btn-primary w-100" href={
              `${IDP_AUTH}?client_id=${IDP_CLIENT}&redirect_uri=${encodeURIComponent(IDP_REDIRECT)}&response_type=code&scope=openid profile&code_challenge_method=S256`
            }>Ingresar con la cuenta institucional</a>
          ) : (
            <form onSubmit={entrar}>
              <label className="form-label small">Identificador (modo desarrollo)</label>
              <input className="form-control mb-2" value={code} onChange={(e) => setCode(e.target.value)}
                placeholder="ST24001" required />
              <label className="form-label small">code_verifier</label>
              <input className="form-control mb-3" value={verifier} onChange={(e) => setVerifier(e.target.value)}
                placeholder="(opcional en dev)" />
              <button className="btn btn-primary w-100" disabled={busy}>
                {busy ? 'Canjeando…' : 'Canjear código'}
              </button>
            </form>
          )}
          {err && <p className="text-danger small mt-2 mb-0">{err}</p>}
          <p className="text-muted small mt-3 mb-0">
            Sesión de 8 h con cookies HttpOnly; el backend canjea el código en el IdP.
          </p>
        </div>
      </div>
    </div>
  )
}

function Expediente({ sesion }) {
  const [exp, setExp] = useState(null)
  const [form, setForm] = useState({ telefono: '', correo: '', direccion: '' })
  const [msg, setMsg] = useState('')
  const cargar = useCallback(() => api.miExpediente().then((d) => {
    setExp(d); setForm({ telefono: d.telefono || '', correo: d.correo || '', direccion: d.direccion || '' })
  }).catch((e) => setMsg(e.message)), [])
  useEffect(cargar, [cargar])
  if (!exp) return <p className="text-muted">{msg || 'Cargando…'}</p>
  const guardar = async () => {
    try { await api.miContacto(form); setMsg('Contacto actualizado'); cargar() }
    catch (e) { setMsg(e.message) }
  }
  return (
    <div className="card"><div className="card-body">
      <h2 className="h5">Mi expediente</h2>
      <dl className="row">
        <dt className="col-sm-3">Nombre</dt><dd className="col-sm-9">{exp.nombre_completo}</dd>
        <dt className="col-sm-3">Identificador</dt><dd className="col-sm-9"><code>{exp.identificador}</code></dd>
        <dt className="col-sm-3">Tipo</dt><dd className="col-sm-9">{exp.tipo}</dd>
        <dt className="col-sm-3">Estado</dt><dd className="col-sm-9">{exp.estado}</dd>
        {exp.datos_academicos && (<>
          <dt className="col-sm-3">Calidad</dt><dd className="col-sm-9">{exp.datos_academicos.calidad}</dd>
          <dt className="col-sm-3">CUM</dt><dd className="col-sm-9">{exp.datos_academicos.cum ?? '—'}</dd>
        </>)}
      </dl>
      <h3 className="h6 mt-3">Contacto (editable)</h3>
      {['telefono', 'correo', 'direccion'].map((k) => (
        <div className="mb-2" key={k}>
          <label className="form-label small text-capitalize">{k}</label>
          <input className="form-control form-control-sm" value={form[k]}
            onChange={(e) => setForm({ ...form, [k]: e.target.value })} />
        </div>
      ))}
      <button className="btn btn-primary btn-sm" onClick={guardar}>Guardar</button>
      {msg && <span className="text-muted small ms-2">{msg}</span>}
    </div></div>
  )
}

function Fotos({ sesion }) {
  const [fotos, setFotos] = useState([])
  const [msg, setMsg] = useState('')
  const inputRef = useRef()
  const tid = sesion.titular_id
  const cargar = useCallback(() => tid && api.fotos(tid).then((d) => setFotos(d.items)).catch((e) => setMsg(e.message)), [tid])
  useEffect(cargar, [cargar])
  const subir = async (e) => {
    const f = e.target.files?.[0]; if (!f) return
    try { await api.subirFoto(tid, f); setMsg('Foto cargada'); cargar() }
    catch (e2) { setMsg(e2.message) }
    e.target.value = ''
  }
  const confirmar = async (fid) => {
    try { await api.confirmarFoto(fid, true); setMsg('Foto confirmada'); cargar() }
    catch (e) { setMsg(e.message) }
  }
  const esStaff = sesion.rol !== 'ESTUDIANTE' && sesion.rol !== 'USUARIO' && sesion.rol !== ''
  const pendientes = fotos.filter((f) => f.estado === 'CARGADA')
  return (
    <div className="card"><div className="card-body">
      <h2 className="h5">Mi fotografía</h2>
      <input ref={inputRef} type="file" accept="image/jpeg,image/png" className="d-none" onChange={subir} />
      <button className="btn btn-outline-primary btn-sm" onClick={() => inputRef.current.click()}>Subir foto (JPG/PNG ≤ {5} MB)</button>
      {msg && <p className="small text-muted mt-2 mb-0">{msg}</p>}
      <ul className="list-group mt-3">
        {fotos.map((f) => (
          <li key={f.id} className="list-group-item d-flex justify-content-between align-items-center">
            <span>#{f.id} · {f.formato} · {(f.tamano_bytes / 1024).toFixed(0)} KB · {f.origen}</span>
            <span>
              <span className={`badge ${f.estado === 'CONFIRMADA' ? 'text-bg-success' : 'text-bg-warning'} me-2`}>{f.estado}</span>
              {esStaff && f.estado === 'CARGADA' && (
                <button className="btn btn-success btn-sm" onClick={() => confirmar(f.id)}>Confirmar</button>
              )}
            </span>
          </li>
        ))}
        {!fotos.length && <li className="list-group-item text-muted">Sin fotos registradas</li>}
      </ul>
      {esStaff && pendientes.length > 0 && (
        <p className="small text-muted mt-2 mb-0">Hay {pendientes.length} foto(s) pendiente(s) de confirmación presencial.</p>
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
  if (!carne) return <p className="text-muted">{sesion.titular_id ? 'Sin carné emitido' : 'La cuenta no tiene titular'}</p>
  return (
    <div className="card"><div className="card-body text-center">
      <h2 className="h5">Carné {carne.codigo}</h2>
      <p className="mb-1">{carne.titular} · <code>{carne.identificador}</code></p>
      <p className="small text-muted">
        {carne.tipo_tramite} · emitido {carne.fecha_emision?.slice(0, 10)} ·
        vence {carne.fecha_vencimiento}
      </p>
      <span className={`badge ${carne.estado === 'EMITIDO' ? 'text-bg-success' : 'text-bg-secondary'}`}>{carne.estado}</span>
      <div className="mt-3">
        <a className="btn btn-outline-primary btn-sm" href={`${API_BASE}/carnes/${carne.codigo}/imprimible`} target="_blank" rel="noreferrer">
          Imprimir
        </a>
      </div>
      {carne.datos_qr && <p className="small text-muted mt-2 mb-0 text-break">QR: {carne.datos_qr.slice(0, 60)}…</p>}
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
  return (
    <div className="card"><div className="card-body">
      <h2 className="h5">Citas para fotografía</h2>
      {msg && <p className="small text-muted">{msg}</p>}
      <h3 className="h6">Mis citas</h3>
      <ul className="list-group mb-3">
        {citas.map((c) => (
          <li key={c.id} className="list-group-item d-flex justify-content-between">
            <span><code>{c.comprobante}</code> · franja #{c.franja_id} · {c.estado}</span>
            {c.estado === 'CONFIRMADA' && <button className="btn btn-outline-danger btn-sm" onClick={() => cancelar(c.id)}>Cancelar</button>}
          </li>
        ))}
        {!citas.length && <li className="list-group-item text-muted">Sin citas</li>}
      </ul>
      <h3 className="h6">Franjas disponibles</h3>
      <ul className="list-group">
        {franjas.map((f) => (
          <li key={f.id} className="list-group-item d-flex justify-content-between align-items-center">
            <span>{f.fecha} · {f.hora_inicio.slice(0, 5)}–{f.hora_fin.slice(0, 5)}</span>
            <span>
              <span className="badge text-bg-light me-2">{f.disponibles}/{f.cupo_max} cupos</span>
              <button className="btn btn-primary btn-sm" disabled={f.disponibles <= 0} onClick={() => reservar(f.id)}>Reservar</button>
            </span>
          </li>
        ))}
        {!franjas.length && <li className="list-group-item text-muted">Sin franjas</li>}
      </ul>
    </div></div>
  )
}

function Carta({ sesion }) {
  const [carta, setCarta] = useState(null)
  const [err, setErr] = useState('')
  useEffect(() => {
    // buscar carta propia vía expediente no expone número; se intenta por listado staff o 404
    setErr('')
  }, [sesion])
  return (
    <div className="card"><div className="card-body">
      <h2 className="h5">Carta de egresado</h2>
      <p className="text-muted small">
        Solo para egresados con carrera finalizada y CUM ≥ 7.0. La emisión la realiza el Encargado
        desde la vista de titulares.
      </p>
      {err && <p className="text-danger small">{err}</p>}
    </div></div>
  )
}

function StaffTitulares({ rol }) {
  const [items, setItems] = useState([])
  const [q, setQ] = useState('')
  const [msg, setMsg] = useState('')
  const [nuevo, setNuevo] = useState({ identificador: '', tipo: 'ESTUDIANTE', nombre_completo: '',
    facultad_codigo: 'FIA', tipo_carta: 'ORDINARIA', carta_referencia: '' })
  const cargar = useCallback(() => api.titulares({ q, tamano: 50 }).then((d) => setItems(d.items)).catch((e) => setMsg(e.message)), [q])
  useEffect(cargar, [cargar])
  const crear = async () => {
    try { await api.crearTitular(nuevo); setMsg('Titular creado'); cargar() }
    catch (e) { setMsg(e.message) }
  }
  const inactivar = async (id) => {
    try { await api.inactivarTitular(id); setMsg('Titular inactivado'); cargar() }
    catch (e) { setMsg(e.message) }
  }
  return (
    <div className="card"><div className="card-body">
      <h2 className="h5">Titulares</h2>
      <div className="input-group input-group-sm mb-3" style={{ maxWidth: 360 }}>
        <input className="form-control" placeholder="Buscar por identificador o nombre" value={q} onChange={(e) => setQ(e.target.value)} />
      </div>
      {msg && <p className="small text-muted">{msg}</p>}
      <table className="table table-sm">
        <thead><tr><th>ID</th><th>Identificador</th><th>Nombre</th><th>Tipo</th><th>Estado</th><th /></tr></thead>
        <tbody>
          {items.map((t) => (
            <tr key={t.id}>
              <td>{t.id}</td><td><code>{t.identificador}</code></td><td>{t.nombre_completo}</td>
              <td>{t.tipo}</td><td>{t.estado}</td>
              <td>{t.estado === 'ACTIVO' && rol !== 'USUARIO' &&
                <button className="btn btn-outline-danger btn-sm" onClick={() => inactivar(t.id)}>Inactivar</button>}</td>
            </tr>
          ))}
        </tbody>
      </table>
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

function EmitirCarne({ onEmitido }) {
  const [f, setF] = useState({ titular_id: '', fotografia_id: '', tipo_tramite: 'EMISION' })
  const [idem, setIdem] = useState(() => crypto.randomUUID())
  const [msg, setMsg] = useState('')
  const emitir = async () => {
    try {
      const c = await api.emitirCarne({ ...f, titular_id: +f.titular_id, fotografia_id: +f.fotografia_id, idempotency_key: idem })
      setMsg(`Carné ${c.codigo} emitido (${c.estado})`)
      setIdem(crypto.randomUUID())
      onEmitido?.(c)
    } catch (e) { setMsg(`${e.status} ${e.message}`) }
  }
  return (
    <div className="card"><div className="card-body">
      <h2 className="h5">Emitir / renovar carné</h2>
      <div className="row g-2" style={{ maxWidth: 520 }}>
        <div className="col-6"><input className="form-control form-control-sm" placeholder="titular_id" value={f.titular_id} onChange={(e) => setF({ ...f, titular_id: e.target.value })} /></div>
        <div className="col-6"><input className="form-control form-control-sm" placeholder="fotografia_id (confirmada)" value={f.fotografia_id} onChange={(e) => setF({ ...f, fotografia_id: e.target.value })} /></div>
        <div className="col-6"><select className="form-select form-select-sm" value={f.tipo_tramite} onChange={(e) => setF({ ...f, tipo_tramite: e.target.value })}>
          <option>EMISION</option><option>RENOVACION</option></select></div>
        <div className="col-6"><button className="btn btn-primary btn-sm" onClick={emitir}>Emitir</button></div>
      </div>
      <p className="small text-muted mt-2 mb-0">Idempotency-Key: <code>{idem}</code> — reenviar el mismo formulario no duplica.</p>
      {msg && <p className="small mt-2 mb-0">{msg}</p>}
    </div></div>
  )
}

function AdminPanel() {
  const [entorno, setEntorno] = useState(null)
  const [bit, setBit] = useState([])
  useEffect(() => {
    api.entorno().then(setEntorno).catch(() => {})
    api.bitacora({ tamano: 30 }).then((d) => setBit(d.items)).catch(() => {})
  }, [])
  return (
    <div className="row g-3">
      <div className="col-md-6"><div className="card"><div className="card-body">
        <h2 className="h5">Entorno</h2>
        {entorno ? <pre className="small mb-0">{JSON.stringify(entorno, null, 2)}</pre> : <p className="text-muted">—</p>}
      </div></div></div>
      <div className="col-md-6"><div className="card"><div className="card-body">
        <h2 className="h5">Bitácora (últimos eventos)</h2>
        <ul className="list-unstyled small mb-0" style={{ maxHeight: 320, overflow: 'auto' }}>
          {bit.map((b) => (
            <li key={b.id} className="border-bottom py-1">
              <code>{b.evento}</code> · {b.resultado} · {b.entidad} {b.entidad_id}
              <div className="text-muted">{b.creado_en?.slice(0, 19)} · req {b.request_id?.slice(0, 8)}</div>
            </li>
          ))}
          {!bit.length && <li className="text-muted">Sin eventos</li>}
        </ul>
      </div></div></div>
    </div>
  )
}

const VISTAS = [
  ['expediente', 'Mi expediente'], ['foto', 'Mi foto'], ['carne', 'Mi carné'],
  ['citas', 'Citas'], ['carta', 'Carta egresado'],
]
const VISTAS_STAFF = [['titulares', 'Titulares'], ['emitir', 'Emitir carné']]

export default function App() {
  const [sesion, setSesion] = useState(null)   // {rol, expira_en, titular_id, sub}
  const [vista, setVista] = useState('expediente')
  const [err, setErr] = useState('')
  const cargada = useRef(false)

  const boot = useCallback(async () => {
    if (cargada.current) return
    cargada.current = true
    // Callback OIDC: ?code=...&state=... en la URL de retorno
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
    setErr('')
  }

  const logout = async () => {
    await api.cerrarSesion().catch(() => {})
    setSesion(null); setVista('expediente')
  }

  if (!sesion) {
    return (<>
      <Login onLogin={login} />
      {err && <p className="text-center text-danger small">{err}</p>}
    </>)
  }

  const esStaff = ['ENCARGADO', 'ADMINISTRADOR'].includes(sesion.rol)
  const esAdmin = sesion.rol === 'ADMINISTRADOR'
  const vistas = [...VISTAS, ...(esStaff ? VISTAS_STAFF : []), ...(esAdmin ? [['admin', 'Admin']] : [])]

  return (
    <div className="container py-4" style={{ maxWidth: 860 }}>
      <header className="d-flex justify-content-between align-items-center mb-3">
        <h1 className="h4 mb-0">Carné Institucional</h1>
        <div className="d-flex align-items-center gap-2">
          <span className="badge text-bg-secondary">{sesion.rol || 'USUARIO'}</span>
          <button className="btn btn-outline-danger btn-sm" onClick={logout}>Cerrar sesión</button>
        </div>
      </header>
      <ul className="nav nav-tabs mb-3">
        {vistas.map(([k, label]) => (
          <li className="nav-item" key={k}>
            <button className={`nav-link ${vista === k ? 'active' : ''}`} onClick={() => setVista(k)}>{label}</button>
          </li>
        ))}
      </ul>
      {vista === 'expediente' && <Expediente sesion={sesion} />}
      {vista === 'foto' && <Fotos sesion={sesion} />}
      {vista === 'carne' && <Carne sesion={sesion} />}
      {vista === 'citas' && <Citas />}
      {vista === 'carta' && <Carta sesion={sesion} />}
      {vista === 'titulares' && <StaffTitulares rol={sesion.rol} />}
      {vista === 'emitir' && <EmitirCarne />}
      {vista === 'admin' && <AdminPanel />}
      <footer className="text-muted small mt-4">TPI115 · sesión compartida en Redis · {API_BASE}</footer>
    </div>
  )
}
