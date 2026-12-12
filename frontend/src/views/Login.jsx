/**
 * Vista de inicio de sesión (Login).
 *
 * Dos modos según la configuración del entorno:
 *
 * 1. **Con IdP real** (VITE_IDP_CLIENT_ID definido): FastAPI inicia OIDC y
 *    guarda state, nonce y PKCE en Redis. El navegador solo recibe la URL de
 *    autorización; el callback regresa a /?code=...&state=... y App.jsx
 *    completa el canje.
 *
 * 2. **Sin IdP** (dev/STUB): formulario manual con identificador
 *    (ej. ST24001) + code_verifier opcional para pruebas del flujo BFF.
 *    En entornos de pruebas muestra las cuentas stub disponibles.
 *
 * El chip de entorno (Desarrollo/Pruebas) solo aparece fuera de PRODUCCION.
 */
import { useEffect, useState } from 'react'
import { api } from '../api'
import { mensajeError } from '../i18n/errores'

// El IdP está configurado en FastAPI. VITE_IDP_CLIENT_ID solo permite
// mostrar el botón; el cliente nunca construye ni conserva datos de PKCE.
const IDP_ENABLED = Boolean(import.meta.env.VITE_IDP_CLIENT_ID)

/**
 * Pantalla de login.
 *
 * @param {(code: string, verifier: string) => Promise<void>} onLogin - callback
 *   de App.jsx que crea la sesión manual STUB.
 * @param {'light'|'dark'} tema - tema activo (para el toggle).
 * @param {(t: string) => void} onTema - cambia el tema.
 * @param {string} errorExterno - error devuelto por el inicio OIDC.
 * @param {boolean} forzarLogin - pide al IdP mostrar el formulario otra vez.
 */
export default function Login({ onLogin, tema, onTema, errorExterno, forzarLogin = false }) {
  const [code, setCode] = useState('')          // identificador (modo STUB)
  const [verifier, setVerifier] = useState('')  // code_verifier manual
  const [err, setErr] = useState('')            // error local del intento
  const [busy, setBusy] = useState(false)       // deshabilita botones en vuelo
  const [entorno, setEntorno] = useState(null)  // /info: app_entorno, node_id

  // Datos del nodo para el chip de entorno y el footer.
  useEffect(() => {
    api.info().then(setEntorno).catch(() => {})
  }, [])
  const esPruebas = !!entorno?.app_entorno && entorno.app_entorno !== 'PRODUCCION'
  const mostrarFormularioIdp = forzarLogin || Boolean(err || errorExterno)

  /**
   * Login manual (STUB): envía identificador + verifier a onLogin, que llama
   * api.crearSesion → POST /sesion con grant stub.
   */
  const entrar = async (e) => {
    e.preventDefault()
    setBusy(true); setErr('')
    try {
      await onLogin(code.trim(), verifier.trim() || 'dev-verifier')
    } catch (e2) {
      setErr(mensajeError(e2) || 'No se pudo iniciar sesión')
    } finally { setBusy(false) }
  }

  /**
   * Login con IdP real: FastAPI crea y almacena state, nonce y PKCE en Redis;
   * el navegador solo recibe la URL de autorización.
   */
  const entrarIdP = async (e) => {
    e.preventDefault()
    // Si el intento anterior falló, pedir al IdP que muestre de nuevo el
    // formulario permite cambiar de correo aunque conserve la sesión SSO.
    const probarOtraCuenta = mostrarFormularioIdp
    setBusy(true); setErr('')
    try {
      const { authorization_url } = await api.iniciarLoginOidc(probarOtraCuenta)
      window.location.assign(authorization_url)
    } catch {
      setErr('No se pudo iniciar el flujo de identidad')
      setBusy(false)
    }
  }

  return (
    <main className="login-wrap">
      {onTema && (
        <button
          type="button"
          className="btn btn-outline-secondary btn-sm login-theme"
          aria-label={tema === 'dark' ? 'Cambiar a tema claro' : 'Cambiar a tema oscuro'}
          aria-pressed={tema === 'light'}
          onClick={() => onTema(tema === 'dark' ? 'light' : 'dark')}
        >{tema === 'dark' ? 'Claro' : 'Oscuro'}</button>
      )}
      <div className="login-card paper">
        <div className="login-brand">
          <div className="login-mark" aria-hidden="true"><img src="/img/minerva-ues.png" alt="" /></div>
          <h1 className="login-title">Carné institucional</h1>
          <p className="login-sub">Universidad de El Salvador</p>
          {/* Chip de entorno: solo visible fuera de PRODUCCION. */}
          {esPruebas && <span className="env-chip">{entorno.app_entorno === 'DESARROLLO' ? 'Desarrollo' : 'Pruebas'}</span>}
        </div>

        {IDP_ENABLED ? (
          <>
            {/* Modo IdP real: el navegador sale al proveedor de identidad. */}
            <button type="button" className="btn btn-primary w-100" onClick={entrarIdP} disabled={busy}>
              {busy ? 'Redirigiendo…' : mostrarFormularioIdp ? 'Probar con otra cuenta' : 'Iniciar sesión con tu cuenta institucional'}
            </button>
            <p className="login-note">Sesión de 8 h; el backend canjea el código en el IdP.</p>
          </>
        ) : (
          /* Modo STUB/dev: formulario manual con identificador. */
          <form onSubmit={entrar}>
            <label className="form-label" htmlFor="login-code">Identificador</label>
            <input id="login-code" className="form-control mb-3" value={code} onChange={(e) => setCode(e.target.value)}
              placeholder="ST24001" required autoFocus autoComplete="username" />
            <details className="login-details mb-3">
              <summary>Opciones de desarrollo</summary>
              <label className="form-label mt-2" htmlFor="login-verifier">code_verifier</label>
              <input id="login-verifier" className="form-control" value={verifier} onChange={(e) => setVerifier(e.target.value)}
                placeholder="(opcional en dev)" autoComplete="off" />
            </details>
            <button className="btn btn-primary w-100" disabled={busy}>
              {busy ? 'Verificando…' : 'Continuar'}
            </button>
          </form>
        )}

        {/* Error local o error heredado del boot (state OIDC inválido). */}
        {(err || errorExterno) && <div className="alert alert-danger small mt-3 mb-0 py-2" role="alert">{err || errorExterno}</div>}

        {/* Ayuda de pruebas: solo en entornos no productivos y sin IdP. */}
        {esPruebas && !IDP_ENABLED && (
          <div className="login-test">
            <p className="login-test-title">Entorno de pruebas</p>
            <p className="login-test-text mb-0">
              Cuentas: <code>estudiante_test</code>, <code>encargado_test</code>, <code>admin_test</code>
              {' '}o cualquier identificador (ST24001, EG24069).
            </p>
          </div>
        )}
      </div>
      <footer className="login-footer">
        {entorno?.node_id ? `Atendido por ${entorno.node_id}` : 'Universidad de El Salvador'}
      </footer>
    </main>
  )
}
