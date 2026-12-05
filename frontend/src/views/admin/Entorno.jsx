import { useEffect, useState } from 'react'
import { api } from '../../api'
import { LoadingBlock } from '../../components/ui/Feedback.jsx'
import { PanelHeader } from '../../components/ui/Panel.jsx'

export default function Entorno() {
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
