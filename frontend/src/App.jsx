import { useCallback, useEffect, useRef, useState } from 'react'
import QRCode from 'qrcode'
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
              <p className="text-muted small mt-2 mb-0">
                Pruebas: <code>estudiante_test</code>, <code>encargado_test</code>, <code>admin_test</code>
                {' '}o cualquier identificador (ST24001, EG24075…).
              </p>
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
    <div className="card"><div className="card-body">
      <h2 className="h5">Mi carné</h2>
      <div className="d-flex gap-3 align-items-start flex-wrap">
        <CarnetCard carne={carne} />
        <div className="d-flex flex-column gap-2">
          <button className="btn btn-primary btn-sm" onClick={() => window.print()}>Imprimir</button>
          <p className="small text-muted mb-0" style={{ maxWidth: 260 }}>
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

// ---------- componentes compartidos de las pantallas de staff ----------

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
  if (!url) return <span className="text-muted small">…</span>
  return <img src={url} alt={alt} className="rounded border" style={{ maxWidth: 110, maxHeight: 140, objectFit: 'cover' }} />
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
        <input className="form-control form-control-sm" style={{ maxWidth: 340 }}
               placeholder={placeholder} value={q} onChange={(e) => setQ(e.target.value)} />
        <button className="btn btn-outline-primary btn-sm">Buscar</button>
      </form>
      {msg && <p className="small text-danger mt-1 mb-0">{msg}</p>}
      {!!items.length && (
        <ul className="list-group list-group-flush small mt-2" style={{ maxWidth: 520 }}>
          {items.map((t) => (
            <li key={t.id} className="list-group-item list-group-item-action py-1"
                onClick={() => { onElegir(t); setItems([]) }}>
              <code>{t.identificador}</code> · {t.nombre_completo} · {t.tipo} · {t.estado}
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

// ---------- Fig. 19: Generar carné (Encargado, CU-02) ----------

function GenerarCarne() {
  const [eleg, setEleg] = useState(null)      // respuesta de /elegibilidad
  const [emitido, setEmitido] = useState(null)
  const [msg, setMsg] = useState('')
  const [idem, setIdem] = useState(() => crypto.randomUUID())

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
      setIdem(crypto.randomUUID())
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
      {msg && <p className="small text-muted">{msg}</p>}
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
              <div className="d-flex gap-2 align-items-start">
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
              <button className="btn btn-primary btn-sm" disabled={!!bloqueos.length} onClick={emitir}>
                Generar carné
              </button>
              <button className="btn btn-outline-secondary btn-sm"
                      onClick={() => { setEleg(null); setEmitido(null); setMsg('') }}>
                Otro titular
              </button>
            </div>
          </div>
        </div>
      )}
      {emitido && (
        <div>
          <div className="alert alert-success py-2 small">
            Carné <code>{emitido.codigo}</code> emitido correctamente.
          </div>
          <div className="d-flex gap-2 align-items-start flex-wrap">
            <CarnetCard carne={emitido} />
            <div className="d-flex flex-column gap-2">
              <button className="btn btn-primary btn-sm" onClick={() => window.print()}>
                Imprimir carné
              </button>
              <button className="btn btn-outline-secondary btn-sm"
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
  const [idem, setIdem] = useState(() => crypto.randomUUID())

  const elegir = async (t) => {
    setEmitida(null); setMsg('')
    try { setEleg(await api.elegibilidad(t.id)) }
    catch (e) { setMsg(`${e.status} ${e.message}`) }
  }
  const emitir = async () => {
    try {
      const c = await api.emitirCarta({ titular_id: eleg.titular.id, idempotency_key: idem })
      setEmitida(c); setIdem(crypto.randomUUID())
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
      {msg && <p className="small text-muted">{msg}</p>}
      {eleg && (
        <div>
          <h3 className="h6">{eleg.titular.nombre_completo} <code className="small">{eleg.titular.identificador}</code></h3>
          <ul className="list-group list-group-flush small mb-3" style={{ maxWidth: 560 }}>
            {requisitos.map((r) => (
              <li key={r.texto} className="list-group-item d-flex align-items-center gap-2 py-1 px-0">
                <span className={r.ok ? 'text-success' : 'text-danger'}>{r.ok ? '✓' : '✗'}</span>
                <span className={r.ok ? '' : 'text-muted'}>{r.texto}</span>
              </li>
            ))}
          </ul>
          <div className="d-flex gap-2">
            <button className="btn btn-primary btn-sm" disabled={!puede} onClick={emitir}>
              Emitir carta
            </button>
            <button className="btn btn-outline-secondary btn-sm"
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
  const [editando, setEditando] = useState(null)   // {titular, form, acad}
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
              <td className="text-nowrap">
                <button className="btn btn-outline-primary btn-sm me-1" onClick={() => abrirEdicion(t)}>Editar</button>
                {t.estado === 'ACTIVO' && rol !== 'USUARIO' &&
                  <button className="btn btn-outline-danger btn-sm" onClick={() => inactivar(t.id)}>Inactivar</button>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {editando && (
        <div className="border rounded p-3 mb-3" style={{ background: '#f8f9fa' }}>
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
const VISTAS_STAFF = [['titulares', 'Titulares'], ['generar', 'Generar carné'], ['carta-staff', 'Carta egresado']]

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
      {vista === 'carne' && <Carne sesion={sesion} />}
      {vista === 'generar' && <GenerarCarne />}
      {vista === 'carta-staff' && <EmitirCarta />}
      {vista === 'admin' && <AdminPanel />}
      <footer className="text-muted small mt-4">TPI115 · sesión compartida en Redis · {API_BASE}</footer>
    </div>
  )
}
