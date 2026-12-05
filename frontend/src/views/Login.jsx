import { useEffect, useState } from 'react'
import { api } from '../api'
import { mensajeError } from '../i18n/errores'

const IDP_AUTH = import.meta.env.VITE_IDP_AUTHORIZE_URL || ''
const IDP_CLIENT = import.meta.env.VITE_IDP_CLIENT_ID || 'carne-pwa'
const IDP_REDIRECT = import.meta.env.VITE_IDP_REDIRECT_URI || `${location.origin}/`

export default function Login({ onLogin, tema, onTema, errorExterno }) {
  const [code, setCode] = useState('')
  const [verifier, setVerifier] = useState('')
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const [entorno, setEntorno] = useState(null)

  useEffect(() => {
    api.info().then(setEntorno).catch(() => {})
  }, [])
  const esPruebas = !!entorno?.app_entorno && entorno.app_entorno !== 'PRODUCCION'

  const entrar = async (e) => {
    e.preventDefault()
    setBusy(true); setErr('')
    try {
      await onLogin(code.trim(), verifier.trim() || 'dev-verifier')
    } catch (e2) {
      setErr(mensajeError(e2) || 'No se pudo iniciar sesión')
    } finally { setBusy(false) }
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
          <div className="login-mark" aria-hidden="true">UES</div>
          <h1 className="login-title">Carné institucional</h1>
          <p className="login-sub">Universidad Experimental</p>
          {esPruebas && <span className="env-chip">{entorno.app_entorno === 'DESARROLLO' ? 'Desarrollo' : 'Pruebas'}</span>}
        </div>

        {IDP_AUTH ? (
          <>
            <a className="btn btn-primary w-100" href={
              `${IDP_AUTH}?client_id=${IDP_CLIENT}&redirect_uri=${encodeURIComponent(IDP_REDIRECT)}&response_type=code&scope=openid profile&code_challenge_method=S256`
            }>Iniciar sesión con tu cuenta institucional</a>
            <p className="login-note">Sesión de 8 h; el backend canjea el código en el IdP.</p>
          </>
        ) : (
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

        {(err || errorExterno) && <div className="alert alert-danger small mt-3 mb-0 py-2" role="alert">{err || errorExterno}</div>}

        {esPruebas && !IDP_AUTH && (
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
        {entorno?.node_id ? `Atendido por ${entorno.node_id}` : 'TPI115'}
      </footer>
    </main>
  )
}
