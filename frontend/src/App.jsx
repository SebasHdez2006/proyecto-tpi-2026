/**
 * Shell principal de la aplicación (App component).
 *
 * Responsabilidades:
 * - Arranque (boot): procesa el retorno del IdP (code+state del flujo OIDC),
 *   canjea la sesión y consulta /sesion/actual para saber rol y titular.
 * - Navegación por vistas: pila de historial para el botón "Volver",
 *   navegación con pills en desktop y barra inferior + hoja "Más" en móvil.
 * - Tema claro/oscuro: persiste en localStorage y actualiza data-theme.
 * - Renderizado condicional por rol: BASE (todos), STAFF (ENCARGADO/ADMIN),
 *   ADMIN (solo ADMINISTRADOR).
 * - OfflineBanner + ErrorBoundary: la app sigue usable sin red (PWA) y un
 *   error en una vista no tumba el shell.
 */
import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from './api'
import ErrorBoundary from './components/ui/ErrorBoundary.jsx'
import OfflineBanner from './components/ui/OfflineBanner.jsx'
import { Icono, VISTA_ICONO } from './components/ui/Iconos.jsx'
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
import UiCatalogo from './views/UiCatalogo.jsx'

// ============================================================
// Shell: app bar + navegación con historial (botón volver)
// ============================================================

// Orden del plan §5.1: uso diario primero (Carné, Citas); el resto en "Más".
const VISTAS_BASE = [
  ['inicio', 'Inicio'], ['carne', 'Mi carné'], ['citas', 'Citas'],
  ['expediente', 'Mi expediente'], ['foto', 'Mi foto'], ['carta', 'Carta egresado'],
]
const VISTAS_STAFF = [
  ['titulares', 'Titulares'], ['fotos-staff', 'Gestionar foto'],
  ['generar', 'Generar carné'], ['carta-staff', 'Emitir carta'],
]
const VISTAS_ADMIN = [['entorno', 'Entorno'], ['bitacora', 'Bitácora']]

// Vista oculta de catálogo de componentes (accesible por ?vista=ui,
// sin entrada en la navegación — herramienta interna de desarrollo).
const VISTAS_EXTRAS = [['ui', 'Componentes']]

const TITULOS = Object.fromEntries(
  [...VISTAS_BASE, ...VISTAS_STAFF, ...VISTAS_ADMIN, ...VISTAS_EXTRAS].map(([k, v]) => [k, v]))
const VISTAS_CLAVES = new Set(Object.keys(TITULOS))

// Destinos de la barra inferior móvil (plan §5.1): 3 principales + "Más".
const INFERIORES = {
  USUARIO: ['inicio', 'carne', 'citas'],
  ENCARGADO: ['titulares', 'fotos-staff', 'generar'],
  ADMINISTRADOR: ['titulares', 'entorno', 'bitacora'],
}

// Mismo redirect_uri que usó Login.jsx al salir al IdP (o el origin actual).
const REDIRECT_URI = () => import.meta.env.VITE_IDP_REDIRECT_URI || `${location.origin}/`

/**
 * Componente raíz: decide entre Login y la app según la sesión.
 *
 * Estados principales:
 * - `sesion`: datos de /sesion/actual (null = no autenticado → Login).
 * - `vista`: clave de la vista actual (controlada por ?vista= inicial).
 * - `pila`: historial de vistas para el botón "Volver" (LIFO).
 * - `err`: error del boot (state OIDC inválido, fallo de canje).
 * - `refresco`: contador que remonta la vista al volver la conexión.
 * - `masAbierto`: hoja "Más" de la barra inferior móvil.
 * - `info`: datos del nodo (/info) para el chip de entorno y footer.
 * - `tema`: 'light' | 'dark' persistido en localStorage.
 */
export default function App() {
  const [sesion, setSesion] = useState(null)
  // Vista inicial: ?vista= de la URL si es válida, si no 'inicio'.
  const [vista, setVista] = useState(() => {
    const v = new URLSearchParams(location.search).get('vista')
    return VISTAS_CLAVES.has(v) ? v : 'inicio'
  })
  const [pila, setPila] = useState([])        // historial para el botón volver
  const [err, setErr] = useState('')
  const [refresco, setRefresco] = useState(0) // incrementa al volver la conexión: remonta la vista
  const [masAbierto, setMasAbierto] = useState(false)
  const [info, setInfo] = useState(null)
  const [tema, setTema] = useState(() => {
    // Tema inicial: localStorage > prefers-color-scheme > 'dark' (fallback).
    try {
      const guardado = localStorage.getItem('tpi115-theme')
      if (guardado) return guardado
      return matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark'
    } catch { return 'dark' }
  })
  // Guard contra doble ejecución de boot en StrictMode (montaje x2 en dev).
  const cargada = useRef(false)

  /**
   * Arranque de la app: corre una sola vez al montar.
   *
   * 1. Si la URL trae ?code=...&state=... es el retorno del IdP tras el login:
   *    valida el state anti-CSRF contra sessionStorage, canjea el código por
   *    sesión y limpia la URL (replaceState) para no re-canjear al refrescar.
   * 2. Consulta /sesion/actual: si hay cookie válida devuelve los datos del
   *    usuario; si no, sesion=null → se muestra Login.
   */
  const boot = useCallback(async () => {
    if (cargada.current) return
    cargada.current = true
    const params = new URLSearchParams(location.search)
    const code = params.get('code')
    const state = params.get('state')
    if (code) {
      // Limpia la URL antes de canjear: si el usuario refresca o comparte el
      // link, el código de un solo uso no debe volver a intentarse.
      history.replaceState({}, '', location.pathname)
      // Retorno del IdP: el state debe coincidir con el guardado al salir
      // (anti-CSRF). Sin state esperado era login STUB/manual.
      const esperado = sessionStorage.getItem('oauth_state')
      const verifier = sessionStorage.getItem('pkce_verifier') || 'dev-verifier'
      sessionStorage.removeItem('oauth_state')
      sessionStorage.removeItem('pkce_verifier')
      if (esperado && state !== esperado) {
        setErr('Respuesta de identidad inválida (state no coincide)')
      } else {
        try {
          await api.crearSesion(code, verifier, REDIRECT_URI())
        } catch (e) { setErr(mensajeError(e)) }
      }
    }
    try {
      setSesion(await api.sesionActual())
    } catch {
      // Sin sesión válida (cookie ausente/expirada): sesion=null → Login.
      setSesion(null)
    }
  }, [])

  useEffect(() => { boot() }, [boot])

  // El panel "Más" se cierra con Escape (accesibilidad de teclado).
  useEffect(() => {
    if (!masAbierto) return
    const onKey = (e) => { if (e.key === 'Escape') setMasAbierto(false) }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [masAbierto])

  // Info del nodo para el chip de entorno y el footer (qué appN atendió).
  useEffect(() => {
    api.info().then(setInfo).catch(() => {})
  }, [])

  // Aplica el tema al DOM y lo persiste: data-theme para nuestros estilos,
  // data-bs-theme para los componentes de Bootstrap.
  useEffect(() => {
    document.documentElement.dataset.theme = tema
    document.documentElement.dataset.bsTheme = tema
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', tema === 'light' ? '#AE152D' : '#1B1B1E')
    try { localStorage.setItem('tpi115-theme', tema) } catch {}
  }, [tema])

  /**
   * Callback de Login exitoso: guarda la sesión, vuelve a 'inicio' y limpia
   * errores previos del boot.
   */
  const login = async (code, verifier) => {
    const res = await api.crearSesion(code, verifier, REDIRECT_URI())
    const actual = await api.sesionActual()
    setSesion({ ...actual, rol: res.rol })
    setVista('inicio'); setPila([]); setErr('')
  }

  /**
   * Cierre de sesión: pide al backend la URL de logout del IdP y navega ahí
   * (el IdP destruye su SSO y redirige de vuelta → próximo login limpio).
   * Si no hay IdP (STUB), limpia el estado local directamente.
   */
  const logout = async () => {
    const res = await api.cerrarSesion(REDIRECT_URI()).catch(() => null)
    if (res?.idp_logout_url) {
      window.scrollTo({ top: 0 })
      window.location.href = res.idp_logout_url
      return
    }
    setSesion(null); setVista('inicio'); setPila([])
  }

  /**
   * Navega a una vista apilándola en el historial (para el botón Volver).
   * Si ya estamos en esa vista no hace nada (evita duplicar en la pila).
   */
  const ir = (v) => {
    if (v === vista) return
    setPila((p) => [...p, vista])
    setVista(v)
    window.scrollTo({ top: 0 })
  }
  /** Vuelve a la vista anterior de la pila (pop). */
  const volver = () => {
    if (!pila.length) return
    const prev = pila[pila.length - 1]
    setPila(pila.slice(0, -1))
    setVista(prev)
    window.scrollTo({ top: 0 })
  }

  // Sin sesión → pantalla de Login (con el tema y error del boot si hubo).
  if (!sesion) {
    return <Login onLogin={login} tema={tema} onTema={setTema} errorExterno={err} />
  }

  // ===== Derivados de la sesión para filtrar vistas por rol =====
  const esStaff = ['ENCARGADO', 'ADMINISTRADOR'].includes(sesion.rol)
  const esAdmin = sesion.rol === 'ADMINISTRADOR'
  const tieneTitular = !!sesion.titular_id
  // Vistas disponibles: las de estudiante solo si tiene titular (staff sin
  // expediente no ve "Mi carné"/"Mi foto"), las de staff/admin según rol.
  const vistas = [
    ...VISTAS_BASE.filter(([k]) => k === 'inicio' || tieneTitular),
    ...(esStaff ? VISTAS_STAFF : []),
    ...(esAdmin ? VISTAS_ADMIN : []),
  ]

  // Barra inferior móvil: hasta 3 destinos propios del rol + "Más" con el resto.
  const clavesVistas = vistas.map(([k]) => k)
  const prefs = INFERIORES[sesion.rol] || []
  // Orden: primero las preferencias del rol, luego el resto hasta 3; el
  // cuarto en adelante va a la hoja "Más".
  const elegidas = [...prefs.filter((k) => clavesVistas.includes(k)),
                    ...clavesVistas.filter((k) => !prefs.includes(k))].slice(0, 3)
  const hayMas = clavesVistas.length > elegidas.length
  const labelDe = (k) => (vistas.find(([vk]) => vk === k) || [k, TITULOS[k] || k])[1]
  const irYLlave = (k) => { setMasAbierto(false); ir(k) }

  /** Renderiza la vista actual según la clave `vista`. */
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
      case 'ui': return esStaff ? <UiCatalogo /> : <Inicio sesion={sesion} ir={ir} />
      default: return <Inicio sesion={sesion} ir={ir} />
    }
  }

  // Chip de entorno: solo visible en PRUEBAS/DESARROLLO (nunca en PRODUCCION).
  const esPruebas = !!info?.app_entorno && info.app_entorno !== 'PRODUCCION'

  return (
    <div className="min-vh-100 d-flex flex-column">
      {/* Skip link: accesibilidad — salta la navegación al contenido. */}
      <a href="#contenido" className="visually-hidden-focusable">Saltar al contenido principal</a>
      <nav className="appbar" aria-label="Navegación principal">
        <div className="container d-flex align-items-center gap-3 py-2">
          <span className="appbar-mark" aria-hidden="true"><img src="/img/minerva-ues.png" alt="" /></span>
          <button type="button" className="btn-back" onClick={volver} disabled={!pila.length} aria-label="Volver a la vista anterior">
            Volver
          </button>
          <div className="flex-grow-1" style={{ minWidth: 0 }}>
            <div className="fw-semibold text-truncate">{TITULOS[vista] || 'Carné Institucional'}</div>
            <div className="text-muted d-flex align-items-center gap-2" style={{ fontSize: 11 }}>
              Universidad de El Salvador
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
        {/* Pills de navegación (desktop): todas las vistas disponibles. */}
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
        {/* key={vista-refresco}: al cambiar de vista o reconectar, la vista se
            remonta limpia (estado fresco, sin residuos de la anterior). */}
        <ErrorBoundary key={`${vista}-${refresco}`}>{renderVista()}</ErrorBoundary>
      </main>

      <footer className="app-footer text-center text-muted small py-3" style={{ borderTop: '1px solid var(--md-divider)' }}>
        {/* Muestra qué nodo atendió la última petición (prueba de balanceo). */}
        {info?.node_id ? `Atendido por ${info.node_id}` : 'Universidad de El Salvador'} · sesión compartida en Redis
      </footer>

      {clavesVistas.length > 1 && (
        <>
          {/* Barra inferior móvil: 3 destinos + "Más" con el resto. */}
          <nav className="bottomnav" aria-label="Navegación inferior">
            {elegidas.map((k) => (
              <button
                key={k}
                type="button"
                className={`bottomnav-item ${vista === k ? 'active' : ''}`}
                aria-current={vista === k ? 'page' : undefined}
                onClick={() => ir(k)}
              >
                <Icono nombre={VISTA_ICONO[k]} size={22} />
                <span>{labelDe(k)}</span>
              </button>
            ))}
            {hayMas && (
              <button
                type="button"
                className={`bottomnav-item ${masAbierto ? 'active' : ''}`}
                aria-expanded={masAbierto}
                aria-haspopup="dialog"
                onClick={() => setMasAbierto((o) => !o)}
              >
                <Icono nombre="mas" size={22} />
                <span>Más</span>
              </button>
            )}
          </nav>
          {/* Hoja "Más": todas las vistas en una lista, con backdrop. */}
          {masAbierto && (
            <div className="mas-backdrop" onClick={() => setMasAbierto(false)}>
              <div
                className="mas-sheet"
                role="dialog"
                aria-modal="true"
                aria-label="Más opciones"
                onClick={(e) => e.stopPropagation()}
              >
                <div className="mas-sheet-titulo">Ir a</div>
                <ul className="mas-lista">
                  {clavesVistas.map((k) => (
                    <li key={k}>
                      <button
                        type="button"
                        className={`mas-item ${vista === k ? 'active' : ''}`}
                        aria-current={vista === k ? 'page' : undefined}
                        onClick={() => irYLlave(k)}
                      >
                        <Icono nombre={VISTA_ICONO[k]} size={20} />
                        <span>{labelDe(k)}</span>
                      </button>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  )
}
