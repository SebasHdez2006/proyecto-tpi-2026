import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from './api'
import ErrorBoundary from './components/ui/ErrorBoundary.jsx'
import OfflineBanner from './components/ui/OfflineBanner.jsx'
import { mensajeError } from './i18n/errores'
import { ROL_LABEL } from './constants'
import Login from './views/Login.jsx'
import Inicio from './views/estudiante/Inicio.jsx'
import Expediente from './views/estudiante/Expediente.jsx'
import Fotos from './views/estudiante/Fotos.jsx'
import Carne from './views/estudiante/Carne.jsx'
import Citas from './views/estudiante/Citas.jsx'
import Carta from './views/estudiante/Carta.jsx'
import Titulares from './views/staff/Titulares.jsx'
import GestionarFotos from './views/staff/GestionarFotos.jsx'
import GenerarCarne from './views/staff/GenerarCarne.jsx'
import EmitirCarta from './views/staff/EmitirCarta.jsx'
import Entorno from './views/admin/Entorno.jsx'
import Bitacora from './views/admin/Bitacora.jsx'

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
const VISTAS_CLAVES = new Set(Object.keys(TITULOS))

export default function App() {
  const [sesion, setSesion] = useState(null)
  const [vista, setVista] = useState(() => {
    const v = new URLSearchParams(location.search).get('vista')
    return VISTAS_CLAVES.has(v) ? v : 'inicio'
  })
  const [pila, setPila] = useState([])        // historial para el botón volver
  const [err, setErr] = useState('')
  const [refresco, setRefresco] = useState(0) // incrementa al volver la conexión: remonta la vista
  const [info, setInfo] = useState(null)
  const [tema, setTema] = useState(() => {
    try {
      const guardado = localStorage.getItem('tpi115-theme')
      if (guardado) return guardado
      return matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark'
    } catch { return 'dark' }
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
      } catch (e) { setErr(mensajeError(e)) }
    }
    try {
      setSesion(await api.sesionActual())
    } catch {
      setSesion(null)
    }
  }, [])

  useEffect(() => { boot() }, [boot])

  useEffect(() => {
    api.info().then(setInfo).catch(() => {})
  }, [])

  useEffect(() => {
    document.documentElement.dataset.theme = tema
    document.documentElement.dataset.bsTheme = tema
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', tema === 'light' ? '#B01218' : '#1B1B1E')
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
    return <Login onLogin={login} tema={tema} onTema={setTema} errorExterno={err} />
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
      case 'inicio': return <Inicio sesion={sesion} ir={ir} />
      case 'expediente': return <Expediente sesion={sesion} />
      case 'foto': return <Fotos sesion={sesion} />
      case 'carne': return <Carne sesion={sesion} />
      case 'citas': return <Citas />
      case 'carta': return <Carta sesion={sesion} />
      case 'titulares': return <Titulares rol={sesion.rol} />
      case 'fotos-staff': return <GestionarFotos />
      case 'generar': return <GenerarCarne />
      case 'carta-staff': return <EmitirCarta />
      case 'entorno': return <Entorno />
      case 'bitacora': return <Bitacora />
      default: return <Inicio sesion={sesion} ir={ir} />
    }
  }

  const esPruebas = !!info?.app_entorno && info.app_entorno !== 'PRODUCCION'

  return (
    <div className="min-vh-100 d-flex flex-column">
      <a href="#contenido" className="visually-hidden-focusable">Saltar al contenido principal</a>
      <nav className="appbar" aria-label="Navegación principal">
        <div className="container d-flex align-items-center gap-3 py-2">
          <span className="appbar-mark" aria-hidden="true">UES</span>
          <button type="button" className="btn-back" onClick={volver} disabled={!pila.length} aria-label="Volver a la vista anterior">
            Volver
          </button>
          <div className="flex-grow-1" style={{ minWidth: 0 }}>
            <div className="fw-semibold text-truncate">{TITULOS[vista] || 'Carné Institucional'}</div>
            <div className="text-muted d-flex align-items-center gap-2" style={{ fontSize: 11 }}>
              Universidad Experimental · TPI115
              {esPruebas && <span className="env-chip">{info.app_entorno === 'DESARROLLO' ? 'Desarrollo' : 'Pruebas'}</span>}
            </div>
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

      <OfflineBanner onReconnect={() => setRefresco((r) => r + 1)} />
      <main id="contenido" className="container flex-grow-1 py-4" style={{ maxWidth: 1120 }}>
        <ErrorBoundary key={`${vista}-${refresco}`}>{renderVista()}</ErrorBoundary>
      </main>

      <footer className="app-footer text-center text-muted small py-3" style={{ borderTop: '1px solid var(--md-divider)' }}>
        {info?.node_id ? `Atendido por ${info.node_id}` : 'TPI115'} · sesión compartida en Redis
      </footer>
    </div>
  )
}
