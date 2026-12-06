/**
 * Vista "Mi expediente" (estudiante).
 *
 * Muestra los datos del titular agrupados en secciones:
 * Identidad, Ubicación académica, Datos académicos (si existen) y Contacto.
 *
 * El estudiante puede editar SOLO su contacto (teléfono, correo, dirección)
 * vía PUT /titulares/{id}/contacto — el resto de campos son de solo lectura
 * (los bloquea el backend: ERR_CAMPO_BLOQUEADO si se intenta).
 *
 * Muestra "Actualizado hace N min" para transparencia de frescura del dato.
 */
import { useCallback, useEffect, useState } from 'react'
import { api } from '../../api'
import { InlineNotice, LoadingBlock, StatusBadge } from '../../components/ui/Feedback.jsx'
import { PanelHeader } from '../../components/ui/Panel.jsx'
import { mensajeError } from '../../i18n/errores'
import { fmtImporte } from '../../lib/formatos'

/**
 * Fila etiqueta/valor del expediente (par dt/dd dentro del <dl> de Seccion).
 * @param {string} label - etiqueta del dato.
 * @param {ReactNode} children - valor; si es null/undefined muestra "Sin dato".
 */
function Fila({ label, children }) {
  return (
    <div className="exp-fila">
      <dt className="exp-label">{label}</dt>
      <dd className="exp-valor">{children ?? 'Sin dato'}</dd>
    </div>
  )
}

/**
 * Sección del expediente: título + lista de filas (dl semántico).
 * @param {string} titulo - encabezado de la sección.
 * @param {ReactNode} children - filas <Fila>.
 */
function Seccion({ titulo, children }) {
  return (
    <section>
      <h2 className="exp-seccion-titulo">{titulo}</h2>
      <dl style={{ margin: 0 }}>{children}</dl>
    </section>
  )
}

/**
 * Expediente del titular autenticado.
 * @param {object} sesion - sesión actual (usa sesion.titular_id).
 */
export default function Expediente({ sesion }) {
  const [exp, setExp] = useState(null)          // expediente completo
  const [actualizado, setActualizado] = useState(null) // timestamp de última carga
  const [form, setForm] = useState({ telefono: '', correo: '', direccion: '' })
  const [msg, setMsg] = useState(null)          // {type, text} del InlineNotice
  const [guardando, setGuardando] = useState(false)

  // OJO: useEffect no debe recibir una función que retorne Promise. React la
  // guarda como cleanup y revienta al desmontar ("promise is not a function").
  const cargar = useCallback(() => {
    api.miExpediente().then((d) => {
      setExp(d); setActualizado(new Date())
      // El formulario de contacto se inicializa con los valores actuales.
      setForm({ telefono: d.telefono || '', correo: d.correo || '', direccion: d.direccion || '' })
    }).catch((e) => setMsg({ type: 'danger', text: mensajeError(e) }))
  }, [])
  useEffect(cargar, [cargar])

  /**
   * Guarda los cambios de contacto (solo esos 3 campos son editables).
   * PUT /titulares/{id}/contacto — el backend ignora/rechaza el resto.
   */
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
          {/* Identidad: datos del titular (solo lectura). */}
          <Seccion titulo="Identidad">
            <Fila label="Nombre">{exp.nombre_completo}</Fila>
            <Fila label="Identificador"><code>{exp.identificador}</code></Fila>
            <Fila label="Tipo">{exp.tipo}</Fila>
            <Fila label="Estado"><StatusBadge value={exp.estado} /></Fila>
            <Fila label="Fecha de nacimiento">{exp.fecha_nacimiento || 'Sin dato'}</Fila>
          </Seccion>
          {/* Ubicación académica: facultad/escuela/carrera + datos de carta de egresado. */}
          <Seccion titulo="Ubicación académica">
            <Fila label="Facultad">{exp.facultad_codigo}</Fila>
            <Fila label="Escuela">{exp.escuela_codigo}</Fila>
            <Fila label="Carrera">{exp.carrera_codigo}</Fila>
            {exp.tipo_carta && <Fila label="Tipo de carta">{exp.tipo_carta}</Fila>}
            {exp.carta_referencia && <Fila label="Carta referencia">{exp.carta_referencia}</Fila>}
          </Seccion>
          {/* Datos académicos: solo si el backend los provee (egresados). */}
          {exp.datos_academicos && (
            <Seccion titulo="Datos académicos">
              <Fila label="Calidad">{exp.datos_academicos.calidad}</Fila>
              <Fila label="CUM">{exp.datos_academicos.cum ?? 'Sin dato'}</Fila>
              <Fila label="Carrera">{exp.datos_academicos.carrera_finalizada ? 'Finalizada' : 'En curso'}</Fila>
              <Fila label="Cuota mensual">{fmtImporte(exp.datos_academicos.cuota_mensual)}</Fila>
            </Seccion>
          )}
          {/* Contacto: valores actuales (espejo del formulario editable). */}
          <Seccion titulo="Contacto">
            <Fila label="Teléfono">{form.telefono || 'Sin dato'}</Fila>
            <Fila label="Correo">{form.correo || 'Sin dato'}</Fila>
            <Fila label="Dirección">{form.direccion || 'Sin dato'}</Fila>
          </Seccion>
        </div>

        {/* Edición de contacto: único bloque modificable del expediente. */}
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
