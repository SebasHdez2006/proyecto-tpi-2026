import { useCallback, useEffect, useState } from 'react'
import { api } from '../../api'
import { StatusBadge } from '../../components/ui/Feedback.jsx'
import { PanelHeader } from '../../components/ui/Panel.jsx'

export default function Expediente({ sesion }) {
  const [exp, setExp] = useState(null)
  const [form, setForm] = useState({ telefono: '', correo: '', direccion: '' })
  const [msg, setMsg] = useState('')
  // OJO: useEffect no debe recibir una función que retorne Promise. React la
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
  const fila = (k, v) => (<><dt className="col-sm-3">{k}</dt><dd className="col-sm-9">{v ?? 'Sin dato'}</dd></>)
  return (
    <section className="panel-section">
      <PanelHeader title="Mi expediente" description="Datos registrados de tu cuenta institucional." />
      <div className="panel-body">
        <dl className="row">
          {fila('Nombre', exp.nombre_completo)}
          {fila('Identificador', <code>{exp.identificador}</code>)}
          {fila('Tipo', exp.tipo)}
          {fila('Estado', <StatusBadge value={exp.estado} />)}
          {exp.datos_academicos && (<>
            {fila('Calidad', exp.datos_academicos.calidad)}
            {fila('CUM', exp.datos_academicos.cum ?? 'Sin dato')}
            {fila('Carrera', exp.datos_academicos.carrera_finalizada ? 'Finalizada' : 'En curso')}
            {fila('Cuota mensual', exp.datos_academicos.cuota_mensual != null ? `$${exp.datos_academicos.cuota_mensual}` : 'Sin dato')}
          </>)}
          {fila('Facultad', exp.facultad_codigo)}
          {fila('Escuela', exp.escuela_codigo)}
          {fila('Carrera (código)', exp.carrera_codigo)}
        </dl>
        <h3 className="h6 mt-4">Contacto (editable)</h3>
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
      </div>
    </section>
  )
}
