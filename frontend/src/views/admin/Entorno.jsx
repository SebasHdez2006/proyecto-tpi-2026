/**
 * Vista "Entorno" (admin) — salud del nodo y configuración efectiva.
 *
 * Panel de diagnóstico para el ADMINISTRADOR:
 * - Cuatro tarjetas de salud: Aplicación (node_id del balanceo), Base de
 *   datos, Redis y Entorno — cada una con estado ok/fail/na.
 * - JSON de la configuración efectiva del nodo (api.entorno) — variables
 *   saneadas por el backend, sin secretos.
 *
 * Consume 4 endpoints en paralelo: /info, /salud, /health y /entorno.
 * Cada uno degrada por separado si falla (catch → estado de error), así un
 * servicio caído no deja la vista en blanco.
 */
import { useEffect, useState } from 'react'
import { api } from '../../api'
import { LoadingBlock } from '../../components/ui/Feedback.jsx'
import { PanelHeader } from '../../components/ui/Panel.jsx'

// Defensa adicional en la vista: el backend ya devuelve una lista permitida
// sin secretos, y aquí también se omiten claves sensibles antes de renderizar.
const CLAVE_SENSIBLE = /(token|secret|password|credential|api[_-]?key|hmac|private[_-]?key|authorization|cookie)/i

function sinClavesSensibles(valor) {
  if (Array.isArray(valor)) return valor.map(sinClavesSensibles)
  if (valor && typeof valor === 'object') {
    return Object.fromEntries(
      Object.entries(valor)
        .filter(([clave]) => !CLAVE_SENSIBLE.test(clave))
        .map(([clave, contenido]) => [clave, sinClavesSensibles(contenido)]),
    )
  }
  return valor
}

/**
 * Tarjeta de salud individual: nombre + valor + estado semáforo.
 * @param {string} nombre - etiqueta del servicio.
 * @param {string} valor - detalle (ej. "PostgreSQL responde").
 * @param {'ok'|'fail'|'na'} estado - ok=correcto, fail=falla, na=sin datos.
 */
function HealthCard({ nombre, valor, estado }) {
  const clase = estado === 'ok' ? 'is-ok' : estado === 'fail' ? 'is-fail' : 'is-na'
  const texto = estado === 'ok' ? 'Correcto' : estado === 'fail' ? 'Fallo' : 'Sin datos'
  return (
    <div className={`health-card ${clase}`}>
      <div className="health-nombre">{nombre}</div>
      <div className="health-valor">{valor}</div>
      <div className="health-estado">{texto}</div>
    </div>
  )
}

export default function Entorno() {
  const [entorno, setEntorno] = useState(null)       // config efectiva del nodo
  const [salud, setSalud] = useState(undefined)     // /salud: estado global OK/DEGRADADO
  const [health, setHealth] = useState(undefined)   // /health: checks por servicio
  const [info, setInfo] = useState(null)            // /info: node_id, app_entorno

  // Las 4 consultas son independientes: cada catch deja un estado de error
  // local para que la vista muestre lo que sí responde.
  useEffect(() => {
    api.entorno().then(setEntorno).catch(() => setEntorno({ error: 'No se pudo consultar' }))
    api.salud().then(setSalud).catch(() => setSalud({ estado: 'DEGRADADO' }))
    api.health().then(setHealth).catch(() => setHealth({ status: 'fail', checks: {} }))
    api.info().then(setInfo).catch(() => {})
  }, [])

  const checks = health?.checks || {}
  const cargando = salud === undefined || health === undefined

  return (
    <section className="panel-section"><div className="panel-body">
      <PanelHeader title="Entorno" description="Salud del nodo que respondió y configuración efectiva. Vista restringida a administradores." />
      {cargando ? <LoadingBlock label="Consultando estado de los servicios" lines={3} /> : (
        <div className="health-grid">
          {/* Aplicación: ok si /salud reporta OK; el node_id demuestra qué
              appN del balanceo atendió (round-robin nginx). */}
          <HealthCard nombre="Aplicación"
            valor={info?.node_id ? `Nodo ${info.node_id}` : '—'}
            estado={salud?.estado === 'OK' ? 'ok' : 'fail'} />
          <HealthCard nombre="Base de datos"
            valor={checks.database === 'ok' ? 'PostgreSQL responde' : checks.database === 'fail' ? 'Sin respuesta' : '—'}
            estado={checks.database === 'ok' ? 'ok' : checks.database === 'fail' ? 'fail' : 'na'} />
          <HealthCard nombre="Redis"
            valor={checks.redis === 'ok' ? 'Sesiones centralizadas' : checks.redis === 'fail' ? 'Sin respuesta' : '—'}
            estado={checks.redis === 'ok' ? 'ok' : checks.redis === 'fail' ? 'fail' : 'na'} />
          {/* Entorno: 'na' (ámbar) si no es PRODUCCION — recordatorio visual
              de que se está en pruebas/desarrollo. */}
          <HealthCard nombre="Entorno"
            valor={info?.app_entorno || entorno?.entorno || '—'}
            estado={info?.app_entorno && info.app_entorno !== 'PRODUCCION' ? 'na' : 'ok'} />
        </div>
      )}
      {entorno ? (
        <>
          <h2 className="h6 mt-4">Configuración del nodo</h2>
          {/* El backend sanea secretos; la vista vuelve a omitir claves sensibles. */}
          <pre className="entorno-pre">{JSON.stringify(sinClavesSensibles(entorno), null, 2)}</pre>
        </>
      ) : cargando ? null : (
        <p className="small text-muted mt-3">La configuración completa no está disponible.</p>
      )}
    </div></section>
  )
}
