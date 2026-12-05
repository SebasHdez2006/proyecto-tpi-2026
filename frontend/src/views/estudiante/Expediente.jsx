import { useCallback, useEffect, useState } from 'react'
import { api } from '../../api'
import { InlineNotice, LoadingBlock, StatusBadge } from '../../components/ui/Feedback.jsx'
import { PanelHeader } from '../../components/ui/Panel.jsx'
import { mensajeError } from '../../i18n/errores'
import { fmtImporte } from '../../lib/formatos'

function Fila({ label, children }) {
  return (
    <div className="exp-fila">
      <dt className="exp-label">{label}</dt>
      <dd className="exp-valor">{children ?? 'Sin dato'}</dd>
    </div>
  )
}

function Seccion({ titulo, children }) {
  return (
    <section>
      <h2 className="exp-seccion-titulo">{titulo}</h2>
      <dl style={{ margin: 0 }}>{children}</dl>
    </section>
  )
}

export default function Expediente({ sesion }) {
  const [exp, setExp] = useState(null)
  const [actualizado, setActualizado] = useState(null)
  const [form, setForm] = useState({ telefono: '', correo: '', direccion: '' })
  const [msg, setMsg] = useState(null)
  const [guardando, setGuardando] = useState(false)
  // OJO: useEffect no debe recibir una función que retorne Promise. React la
  // guarda como cleanup y revienta al desmontar ("promise is not a function").
  const cargar = useCallback(() => {
    api.miExpediente().then((d) => {
      setExp(d); setActualizado(new Date())
      setForm({ telefono: d.telefono || '', correo: d.correo || '', direccion: d.direccion || '' })
    }).catch((e) => setMsg({ type: 'danger', text: mensajeError(e) }))
  }, [])
  useEffect(cargar, [cargar])

  const guardar = async () => {
    setGuardando(true)
    try {
      await api.miContacto(form)
      setMsg({ type: 'success', text: 'Contacto actualizado.' })
      cargar()
    } catch (e) { setMsg({ type: 'danger', text: mensajeError(e) }) }
    finally { setGuardando(false) }
  }

  if (!exp) {
    return (
      <section className="panel-section">
        <PanelHeader title="Mi expediente" description="Datos registrados de tu cuenta institucional." />
        <div className="panel-body">
          {msg ? <InlineNotice type={msg.type}>{msg.text}</InlineNotice> : <LoadingBlock label="Cargando tu expediente" lines={6} />}
        </div>
      </section>
    )
  }

  const haceMin = actualizado ? Math.max(0, Math.round((Date.now() - actualizado) / 60000)) : null

  return (
    <section className="panel-section">
      <PanelHeader
        title="Mi expediente"
        description="Datos registrados de tu cuenta institucional."
        actions={haceMin != null && <span className="actualizado-en">Actualizado {haceMin === 0 ? 'recién' : `hace ${haceMin} min`}</span>}
      />
      <div className="panel-body">
        <InlineNotice type={msg?.type}>{msg?.text}</InlineNotice>
        <div className="expediente-grid">
          <Seccion titulo="Identidad">
            <Fila label="Nombre">{exp.nombre_completo}</Fila>
            <Fila label="Identificador"><code>{exp.identificador}</code></Fila>
            <Fila label="Tipo">{exp.tipo}</Fila>
            <Fila label="Estado"><StatusBadge value={exp.estado} /></Fila>
            <Fila label="Fecha de nacimiento">{exp.fecha_nacimiento || 'Sin dato'}</Fila>
          </Seccion>
          <Seccion titulo="Ubicación académica">
            <Fila label="Facultad">{exp.facultad_codigo}</Fila>
            <Fila label="Escuela">{exp.escuela_codigo}</Fila>
            <Fila label="Carrera">{exp.carrera_codigo}</Fila>
            {exp.tipo_carta && <Fila label="Tipo de carta">{exp.tipo_carta}</Fila>}
            {exp.carta_referencia && <Fila label="Carta referencia">{exp.carta_referencia}</Fila>}
          </Seccion>
          {exp.datos_academicos && (
            <Seccion titulo="Datos académicos">
              <Fila label="Calidad">{exp.datos_academicos.calidad}</Fila>
              <Fila label="CUM">{exp.datos_academicos.cum ?? 'Sin dato'}</Fila>
              <Fila label="Carrera">{exp.datos_academicos.carrera_finalizada ? 'Finalizada' : 'En curso'}</Fila>
              <Fila label="Cuota mensual">{fmtImporte(exp.datos_academicos.cuota_mensual)}</Fila>
            </Seccion>
          )}
          <Seccion titulo="Contacto">
            <Fila label="Teléfono">{form.telefono || 'Sin dato'}</Fila>
            <Fila label="Correo">{form.correo || 'Sin dato'}</Fila>
            <Fila label="Dirección">{form.direccion || 'Sin dato'}</Fila>
          </Seccion>
        </div>

        <h2 className="exp-seccion-titulo">Editar contacto</h2>
        <div className="row g-2" style={{ maxWidth: 640 }}>
          {[
            ['telefono', 'Teléfono', 'tel'],
            ['correo', 'Correo', 'email'],
            ['direccion', 'Dirección', 'street-address'],
          ].map(([k, label, ac]) => (
            <div className="col-md-4" key={k}>
              <label className="form-label small" htmlFor={`exp-${k}`}>{label}</label>
              <input id={`exp-${k}`} className="form-control form-control-sm" value={form[k]}
                autoComplete={ac}
                onChange={(e) => setForm({ ...form, [k]: e.target.value })} />
            </div>
          ))}
        </div>
        <button className="btn btn-primary btn-sm mt-2" onClick={guardar} disabled={guardando}>
          {guardando ? 'Guardando…' : 'Guardar cambios'}
        </button>
      </div>
    </section>
  )
}
