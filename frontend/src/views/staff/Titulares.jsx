/**
 * Vista "Titulares" (staff) — directorio y gestión de titulares.
 *
 * Funcionalidades:
 * - Búsqueda por identificador/nombre (GET /titulares?q=, tamano=50).
 * - Filtros por tipo (ESTUDIANTE/DOCENTE/EMPLEADO) y estado (ACTIVO/INACTIVO)
 *   con chips; paginación cliente de 15 por página.
 * - Edición inline: datos personales + contacto + adscripción académica
 *   (cascada facultad→escuela→carrera vía catálogo INT-07) + datos académicos
 *   (solo ESTUDIANTE: calidad, CUM, carrera_finalizada, cuota).
 * - Inactivación de titulares (solo staff, POST /titulares/{id}/inactivar).
 * - Creación de titular (solo staff, POST /titulares) con tipo_carta
 *   automático según tipo (RN-04: ESTUDIANTE→NUEVO_INGRESO, resto→CONTRATACION).
 *
 * La cascada académica (useNiveles) maneja los dos esquemas de catálogo:
 * oficial UES de 2 niveles (facultad→carrera) y el de 3 niveles
 * (facultad→escuela→carrera).
 */
import { useCallback, useEffect, useState } from 'react'
import { api } from '../../api'
import { LoadingBlock, StatusBadge } from '../../components/ui/Feedback.jsx'
import { PaginationControls } from '../../components/ui/Panel.jsx'
import { mensajeError } from '../../i18n/errores'

const ES_STAFF = (rol) => ['ENCARGADO', 'ADMINISTRADOR'].includes(rol)

/**
 * Hook: carga los niveles académicos en cascada según facultad/escuela.
 *
 * Catálogo INT-07 en cascada: ?facultad= devuelve escuelas (catálogo de 3
 * niveles) o vacío si es el oficial UES de 2 niveles — ahí ?carreras=true
 * devuelve las carreras directo bajo la facultad. Con ?escuela= devuelve
 * las carreras de esa escuela.
 *
 * @param {string} facultad - código de facultad seleccionada.
 * @param {string} escuela - código de escuela seleccionada.
 * @returns {{nivel2: Array, carreras: Array}} opciones del siguiente nivel.
 */
function useNiveles(facultad, escuela) {
  const [data, setData] = useState({ nivel2: [], carreras: [] })
  useEffect(() => {
    let vivo = true
    const vacio = { nivel2: [], carreras: [] }
    if (!facultad && !escuela) { setData(vacio); return undefined }
    ;(async () => {
      try {
        if (escuela) {
          // Escuela elegida → sus carreras.
          const d = await api.adscripciones({ escuela })
          if (vivo) setData({ nivel2: [], carreras: d.items || [] })
          return
        }
        const d = await api.adscripciones({ facultad })
        const items = d.items || []
        if (items.length) {
          // Catálogo de 3 niveles: la facultad devuelve escuelas.
          if (vivo) setData({ nivel2: items, carreras: [] })
        } else {
          // Catálogo de 2 niveles: sin escuelas → carreras directas.
          const dc = await api.adscripciones({ facultad, carreras: true })
          if (vivo) setData({ nivel2: [], carreras: dc.items || [] })
        }
      } catch { if (vivo) setData(vacio) }
    })()
    // `vivo` evita setState tras desmontar o cambio de selección.
    return () => { vivo = false }
  }, [facultad, escuela])
  return data
}

/**
 * Opciones de facultad: el catálogo oficial + el valor actual si aún no
 * está cargado (o es un código legado como los del seed).
 */
function opcionesConActual(actual, items) {
  return actual && !items.some((i) => i.codigo === actual)
    ? [{ codigo: actual, nombre: 'actual' }, ...items]
    : items
}

/**
 * Directorio de titulares.
 * @param {string} rol - rol de la sesión ('ENCARGADO'|'ADMINISTRADOR' habilitan staff).
 */
export default function Titulares({ rol }) {
  const [items, setItems] = useState(null)     // null=cargando inicial
  const [cargando, setCargando] = useState(true)
  const [q, setQ] = useState('')               // término de búsqueda
  const [msg, setMsg] = useState('')           // mensaje de operación
  const [editando, setEditando] = useState(null) // {titular, form, acad}
  const [pagina, setPagina] = useState(0)
  const [filtroTipo, setFiltroTipo] = useState('')
  const [filtroEstado, setFiltroEstado] = useState('')
  const [facs, setFacs] = useState([])         // catálogo de facultades
  const [nuevo, setNuevo] = useState({ identificador: '', tipo: 'ESTUDIANTE', nombre_completo: '',
    facultad_codigo: '', escuela_codigo: '', carrera_codigo: '', carta_referencia: '' })
  // Catálogos en cascada para los formularios de creación y edición.
  const catNuevo = useNiveles(nuevo.facultad_codigo, nuevo.escuela_codigo)
  const catEdicion = useNiveles(editando?.form?.facultad_codigo, editando?.form?.escuela_codigo)

  /** Recarga la lista (búsqueda + filtro de estado del servidor). */
  const cargar = useCallback(() => {
    setCargando(true)
    api.titulares({ q, tamano: 50, estado: filtroEstado || undefined })
      .then((d) => setItems(d.items))
      .catch((e) => setMsg(mensajeError(e)))
      .finally(() => setCargando(false))
  }, [q, filtroEstado])
  useEffect(cargar, [cargar])
  // Catálogo de facultades para los selects (una sola vez).
  useEffect(() => {
    api.adscripciones().then((d) => setFacs(d.items || [])).catch(() => {})
  }, [])
  // Cambiar búsqueda/filtros vuelve a la primera página.
  useEffect(() => setPagina(0), [q, filtroTipo, filtroEstado])

  /** Crea un titular (POST /titulares) — solo staff. */
  const crear = async () => {
    // tipo_carta va amarrado al tipo por ck_titular_tipo_carta (RN-04):
    // ESTUDIANTE → NUEVO_INGRESO; DOCENTE/EMPLEADO → CONTRATACION.
    const tipo_carta = nuevo.tipo === 'ESTUDIANTE' ? 'NUEVO_INGRESO' : 'CONTRATACION'
    const body = Object.fromEntries(
      Object.entries({ ...nuevo, tipo_carta }).filter(([, v]) => v !== '' && v != null))
    try { await api.crearTitular(body); setMsg('Titular creado'); cargar() }
    catch (e) { setMsg(mensajeError(e)) }
  }

  /** Inactiva un titular (POST /titulares/{id}/inactivar) — solo staff. */
  const inactivar = async (id) => {
    try { await api.inactivarTitular(id); setMsg('Titular inactivado'); cargar() }
    catch (e) { setMsg(mensajeError(e)) }
  }

  /**
   * Abre el formulario de edición cargando la elegibilidad del titular
   * (trae titular + datos académicos en una sola consulta).
   */
  const abrirEdicion = async (t) => {
    try {
      const e = await api.elegibilidad(t.id)
      setEditando({
        titular: e.titular,
        form: {
          nombre_completo: e.titular.nombre_completo, telefono: e.titular.telefono ?? '',
          correo: e.titular.correo ?? '', direccion: e.titular.direccion ?? '',
          facultad_codigo: e.titular.facultad_codigo, escuela_codigo: e.titular.escuela_codigo ?? '',
          carrera_codigo: e.titular.carrera_codigo ?? '',
        },
        acad: e.datos_academicos ? {
          calidad: e.datos_academicos.calidad,
          cum: e.datos_academicos.cum ?? '',
          carrera_finalizada: e.datos_academicos.carrera_finalizada ?? false,
          cuota_mensual: e.datos_academicos.cuota_mensual ?? '',
        } : null,
      })
    } catch (e) { setMsg(mensajeError(e)) }
  }

  /**
   * Guarda la edición: PUT de datos personales + PUT de datos académicos
   * (solo si es ESTUDIANTE y tiene bloque académico). Los campos vacíos se
   * omiten del body para no sobreescribir con null.
   */
  const guardar = async () => {
    const { titular, form, acad } = editando
    try {
      await api.editarTitular(titular.id, Object.fromEntries(
        Object.entries(form).filter(([, v]) => v !== '' && v != null)))
      if (titular.tipo === 'ESTUDIANTE' && acad) {
        const body = {}
        if (acad.calidad) body.calidad = acad.calidad
        if (acad.cum !== '') body.cum = parseFloat(acad.cum)
        if (acad.carrera_finalizada != null) body.carrera_finalizada = acad.carrera_finalizada
        if (acad.cuota_mensual !== '') body.cuota_mensual = parseFloat(acad.cuota_mensual)
        if (Object.keys(body).length) await api.editarDatosAcademicos(titular.id, body)
      }
      setEditando(null); setMsg('Datos guardados'); cargar()
    } catch (e) { setMsg(mensajeError(e)) }
  }

  // Filtro de tipo es solo cliente (el servidor filtra por estado).
  const filtrados = (items || []).filter((t) => !filtroTipo || t.tipo === filtroTipo)
  const staff = ES_STAFF(rol)
  const lista = filtrados
  const porPagina = 15
  const totalPaginas = Math.max(1, Math.ceil(lista.length / porPagina))
  const paginaActual = Math.min(pagina, totalPaginas - 1)
  const listaPagina = lista.slice(paginaActual * porPagina, (paginaActual + 1) * porPagina)

  return (
    <section className="panel-section">
      <div className="panel-body">
        <h2 className="panel-title">Gestionar datos personales</h2>
        <div className="mb-3" style={{ maxWidth: 460 }}>
          <label className="form-label small" htmlFor="buscar-titulares">Buscar titular</label>
          <input id="buscar-titulares" className="form-control" placeholder="Identificador o nombre" value={q} onChange={(e) => setQ(e.target.value)} />
          <div className="form-text">La tabla se actualiza al escribir.</div>
        </div>
        {/* Chips de filtro: tipo y estado (aria-pressed para lectores). */}
        <div className="filtro-chips" role="group" aria-label="Filtrar por tipo">
          <span className="small text-muted">Tipo:</span>
          {['', 'ESTUDIANTE', 'DOCENTE', 'EMPLEADO'].map((t) => (
            <button key={t || 'todos'} type="button" className="chip-filtro"
                    aria-pressed={filtroTipo === t} onClick={() => setFiltroTipo(t)}>
              {t || 'Todos'}
            </button>
          ))}
          <span className="small text-muted ms-2">Estado:</span>
          {['', 'ACTIVO', 'INACTIVO'].map((e) => (
            <button key={e || 'todos'} type="button" className="chip-filtro"
                    aria-pressed={filtroEstado === e} onClick={() => setFiltroEstado(e)}>
              {e === 'ACTIVO' ? 'Activo' : e === 'INACTIVO' ? 'Inactivo' : 'Todos'}
            </button>
          ))}
        </div>
        {msg && <div className="alert alert-info small py-2">{msg}</div>}
        {items === null ? <LoadingBlock label="Cargando titulares" lines={4} /> : (
        <div className="table-responsive">
          {/* table-mobile-stack: en móvil las celdas se apilan con data-label. */}
          <table className="table table-sm align-middle table-mobile-stack">
            <thead><tr><th className="d-none d-md-table-cell">ID</th><th>Identificador</th><th>Nombre</th><th className="d-none d-lg-table-cell">Tipo</th><th>Estado</th><th /></tr></thead>
            <tbody>
              {listaPagina.map((t) => (
                <tr key={t.id}>
                  <td className="d-none d-md-table-cell" data-label="ID">{t.id}</td><td data-label="Identificador"><code>{t.identificador}</code></td><td data-label="Nombre">{t.nombre_completo}</td>
                  <td className="d-none d-lg-table-cell" data-label="Tipo">{t.tipo}</td>
                  <td data-label="Estado"><StatusBadge value={t.estado} /></td>
                  <td className="text-nowrap actions-cell">
                    <button className="btn btn-outline-primary btn-sm me-1" onClick={() => abrirEdicion(t)}>Editar</button>
                    {staff && t.estado === 'ACTIVO' &&
                      <button className="btn btn-outline-danger btn-sm" onClick={() => inactivar(t.id)}>Inactivar</button>}
                  </td>
                </tr>
              ))}
              {!items.length && <tr><td colSpan="6" className="text-muted text-center py-3">Sin resultados</td></tr>}
            </tbody>
          </table>
          <PaginationControls pagina={paginaActual} total={lista.length} porPagina={porPagina} onChange={setPagina} />
        </div>
        )}
        {cargando && items !== null && <p className="small text-muted mt-2" role="status">Actualizando resultados...</p>}

        {/* Formulario de edición inline (aparece al pulsar "Editar"). */}
        {editando && (
          <div className="border rounded p-3 mb-3" style={{ background: 'var(--md-surface-high)' }}>
            <h2 className="h6">Editar: {editando.titular.nombre_completo} <code className="small">{editando.titular.identificador}</code></h2>
            <div className="row g-2">
              <div className="col-md-6"><label className="small">Nombre completo</label>
                <input className="form-control form-control-sm" aria-label="Nombre completo" value={editando.form.nombre_completo}
                       onChange={(e) => setEditando({ ...editando, form: { ...editando.form, nombre_completo: e.target.value } })} /></div>
              <div className="col-md-3"><label className="small">Teléfono</label>
                <input className="form-control form-control-sm" aria-label="Teléfono" value={editando.form.telefono}
                       onChange={(e) => setEditando({ ...editando, form: { ...editando.form, telefono: e.target.value } })} /></div>
              <div className="col-md-3"><label className="small">Correo</label>
                <input className="form-control form-control-sm" aria-label="Correo" value={editando.form.correo}
                       onChange={(e) => setEditando({ ...editando, form: { ...editando.form, correo: e.target.value } })} /></div>
              <div className="col-md-6"><label className="small">Dirección</label>
                <input className="form-control form-control-sm" aria-label="Dirección" value={editando.form.direccion}
                       onChange={(e) => setEditando({ ...editando, form: { ...editando.form, direccion: e.target.value } })} /></div>
              <div className="col-md-2"><label className="small">Facultad</label>
                {facs.length ? (
                  <select className="form-select form-select-sm" aria-label="Facultad" value={editando.form.facultad_codigo}
                          onChange={(e) => setEditando({ ...editando, form: { ...editando.form,
                            facultad_codigo: e.target.value, escuela_codigo: '', carrera_codigo: '' } })}>
                    <option value="" disabled>Elegir…</option>
                    {opcionesConActual(editando.form.facultad_codigo, facs).map((f) => (
                      <option key={f.codigo} value={f.codigo}>{f.codigo} — {f.nombre}</option>))}
                  </select>
                ) : (
                  <input className="form-control form-control-sm" aria-label="Facultad" value={editando.form.facultad_codigo}
                         onChange={(e) => setEditando({ ...editando, form: { ...editando.form, facultad_codigo: e.target.value } })} />
                )}</div>
              <div className="col-md-2"><label className="small">Escuela</label>
                <input className="form-control form-control-sm" aria-label="Escuela" list="ads-esc-ed"
                       value={editando.form.escuela_codigo}
                       onChange={(e) => setEditando({ ...editando, form: { ...editando.form,
                         escuela_codigo: e.target.value, carrera_codigo: '' } })} />
                <datalist id="ads-esc-ed">
                  {catEdicion.nivel2.map((s) => <option key={s.codigo} value={s.codigo}>{s.nombre}</option>)}
                </datalist></div>
              <div className="col-md-2"><label className="small">Carrera</label>
                <input className="form-control form-control-sm" aria-label="Carrera" list="ads-car-ed"
                       value={editando.form.carrera_codigo}
                       onChange={(e) => setEditando({ ...editando, form: { ...editando.form, carrera_codigo: e.target.value } })} />
                <datalist id="ads-car-ed">
                  {catEdicion.carreras.map((c) => <option key={c.codigo} value={c.codigo}>{c.nombre}</option>)}
                </datalist></div>
            </div>
            {/* Datos académicos: solo para ESTUDIANTE con bloque académico. */}
            {editando.titular.tipo === 'ESTUDIANTE' && editando.acad && (
              <>
                <h3 className="h6 mt-3">Datos académicos</h3>
                <div className="row g-2">
                  <div className="col-md-3"><label className="small">Calidad</label>
                    <select className="form-select form-select-sm" aria-label="Calidad académica" value={editando.acad.calidad}
                            onChange={(e) => setEditando({ ...editando, acad: { ...editando.acad, calidad: e.target.value } })}>
                      {['ESTUDIANTE', 'EGRESADO', 'GRADUADO'].map((c) => <option key={c}>{c}</option>)}</select></div>
                  <div className="col-md-2"><label className="small">CUM (0 a 10)</label>
                    <input className="form-control form-control-sm" aria-label="CUM" type="number" step="0.1" min="0" max="10"
                           value={editando.acad.cum}
                           onChange={(e) => setEditando({ ...editando, acad: { ...editando.acad, cum: e.target.value } })} /></div>
                  <div className="col-md-3 d-flex align-items-end">
                    <div className="form-check">
                      <input className="form-check-input" type="checkbox" id="fin-carrera"
                             checked={!!editando.acad.carrera_finalizada}
                             onChange={(e) => setEditando({ ...editando, acad: { ...editando.acad, carrera_finalizada: e.target.checked } })} />
                      <label className="form-check-label small" htmlFor="fin-carrera">Carrera finalizada</label>
                    </div></div>
                  <div className="col-md-2"><label className="small">Cuota mensual $</label>
                    <input className="form-control form-control-sm" aria-label="Cuota mensual" type="number" step="0.01" min="0"
                           value={editando.acad.cuota_mensual}
                           onChange={(e) => setEditando({ ...editando, acad: { ...editando.acad, cuota_mensual: e.target.value } })} /></div>
                </div>
              </>
            )}
            <div className="mt-3 d-flex gap-2">
              <button className="btn btn-primary btn-sm" onClick={guardar}>Guardar</button>
              <button className="btn btn-outline-secondary btn-sm" onClick={() => setEditando(null)}>Cancelar</button>
            </div>
          </div>
        )}

        {/* Formulario de creación (colapsable, solo staff). */}
        {staff && (
          <details className="mt-3"><summary className="small">Nuevo titular</summary>
            <div className="row g-2 mt-1">
              <div className="col-md-3"><input className="form-control form-control-sm" aria-label="Identificador del nuevo titular" placeholder="Identificador" value={nuevo.identificador} onChange={(e) => setNuevo({ ...nuevo, identificador: e.target.value })} /></div>
              <div className="col-md-2"><select className="form-select form-select-sm" aria-label="Tipo de nuevo titular" value={nuevo.tipo} onChange={(e) => setNuevo({ ...nuevo, tipo: e.target.value })}>
                {['ESTUDIANTE', 'DOCENTE', 'EMPLEADO'].map((t) => <option key={t}>{t}</option>)}</select></div>
              <div className="col-md-4"><input className="form-control form-control-sm" aria-label="Nombre completo del nuevo titular" placeholder="Nombre completo" value={nuevo.nombre_completo} onChange={(e) => setNuevo({ ...nuevo, nombre_completo: e.target.value })} /></div>
              <div className="col-md-3">
                {facs.length ? (
                  <select className="form-select form-select-sm" aria-label="Facultad del nuevo titular" value={nuevo.facultad_codigo}
                          onChange={(e) => setNuevo({ ...nuevo, facultad_codigo: e.target.value, escuela_codigo: '', carrera_codigo: '' })}>
                    <option value="" disabled>Facultad…</option>
                    {opcionesConActual(nuevo.facultad_codigo, facs).map((f) => (
                      <option key={f.codigo} value={f.codigo}>{f.codigo} — {f.nombre}</option>))}
                  </select>
                ) : (
                  <input className="form-control form-control-sm" aria-label="Facultad del nuevo titular" placeholder="Facultad (ej. FIA)" value={nuevo.facultad_codigo} onChange={(e) => setNuevo({ ...nuevo, facultad_codigo: e.target.value })} />
                )}</div>
              <div className="col-md-3"><input className="form-control form-control-sm" aria-label="Escuela del nuevo titular" list="ads-esc-nuevo" placeholder="Escuela (DOCENTE/EMPLEADO)"
                     value={nuevo.escuela_codigo}
                     onChange={(e) => setNuevo({ ...nuevo, escuela_codigo: e.target.value, carrera_codigo: '' })} />
                <datalist id="ads-esc-nuevo">
                  {catNuevo.nivel2.map((s) => <option key={s.codigo} value={s.codigo}>{s.nombre}</option>)}
                </datalist></div>
              <div className="col-md-3"><input className="form-control form-control-sm" aria-label="Carrera del nuevo titular" list="ads-car-nuevo" placeholder="Carrera (ESTUDIANTE)"
                     value={nuevo.carrera_codigo}
                     onChange={(e) => setNuevo({ ...nuevo, carrera_codigo: e.target.value })} />
                <datalist id="ads-car-nuevo">
                  {catNuevo.carreras.map((c) => <option key={c.codigo} value={c.codigo}>{c.nombre}</option>)}
                </datalist></div>
              <div className="col-md-3"><input className="form-control form-control-sm" aria-label="Carta de referencia" placeholder="Carta referencia" value={nuevo.carta_referencia} onChange={(e) => setNuevo({ ...nuevo, carta_referencia: e.target.value })} /></div>
              <div className="col-md-3 d-flex align-items-end">
                <button className="btn btn-primary btn-sm" onClick={crear}>Crear</button>
                <span className="small text-muted ms-2">{nuevo.tipo === 'ESTUDIANTE' ? 'Carta: nuevo ingreso' : 'Carta: contratación'}</span>
              </div>
            </div>
          </details>
        )}
      </div>
    </section>
  )
}
