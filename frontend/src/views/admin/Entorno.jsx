import { useEffect, useState } from 'react'
import { api } from '../../api'
import { LoadingBlock } from '../../components/ui/Feedback.jsx'
import { PanelHeader } from '../../components/ui/Panel.jsx'

function HealthCard({ nombre, valor, estado }) {
  // estado: 'ok' | 'fail' | 'na'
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
  const [entorno, setEntorno] = useState(null)
  const [salud, setSalud] = useState(undefined)
  const [health, setHealth] = useState(undefined)
  const [info, setInfo] = useState(null)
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
          <HealthCard nombre="Aplicación"
            valor={info?.node_id ? `Nodo ${info.node_id}` : '—'}
            estado={salud?.estado === 'OK' ? 'ok' : 'fail'} />
          <HealthCard nombre="Base de datos"
            valor={checks.database === 'ok' ? 'PostgreSQL responde' : checks.database === 'fail' ? 'Sin respuesta' : '—'}
            estado={checks.database === 'ok' ? 'ok' : checks.database === 'fail' ? 'fail' : 'na'} />
          <HealthCard nombre="Redis"
            valor={checks.redis === 'ok' ? 'Sesiones centralizadas' : checks.redis === 'fail' ? 'Sin respuesta' : '—'}
            estado={checks.redis === 'ok' ? 'ok' : checks.redis === 'fail' ? 'fail' : 'na'} />
          <HealthCard nombre="Entorno"
            valor={info?.app_entorno || entorno?.entorno || '—'}
            estado={info?.app_entorno && info.app_entorno !== 'PRODUCCION' ? 'na' : 'ok'} />
        </div>
      )}
      {entorno ? (
        <>
          <h3 className="h6 mt-4">Configuración del nodo</h3>
          <pre className="entorno-pre">{JSON.stringify(entorno, null, 2)}</pre>
        </>
      ) : cargando ? null : (
        <p className="small text-muted mt-3">La configuración completa no está disponible.</p>
      )}
    </div></section>
  )
}
