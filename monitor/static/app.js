/* Monitor TPI115 — SPA vanilla. Consume /api/* del propio monitor.
 *
 * Sin framework ni build: un solo <script> que llena el DOM a mano.
 * Estructura:
 *   - state: tabla activa, paginación, búsqueda y caché de referencias FK.
 *   - api(): wrapper de fetch con manejo de errores uniforme.
 *   - renderNav/cargarRows: menú lateral y grid paginado.
 *   - abrirModal/leerForm/guardarModal/borrarModal: CRUD por fila.
 *   - pintarOidc + init: utilidades OIDC/cuentas/sesiones de carga.
 */
const $ = (s) => document.querySelector(s)
// Estado global de la SPA: meta (esquema del monitor), tabla activa,
// paginación, término de búsqueda y orden (sort está declarado pero el
// grid ordena por pk; queda para uso futuro).
const state = { meta: null, tabla: null, page: 1, size: 50, q: '', sort: null }
// Caché de /api/refs/{ref}: evita repetir la query de opciones FK cada vez
// que se abre el modal sobre la misma referencia.
const REF_CACHE = {}

/**
 * Wrapper de fetch para /api/* del monitor.
 * - Serializa body a JSON si viene; deserializa la respuesta.
 * - 204 (DELETE) -> null; error HTTP -> Error con data.detail (FastAPI).
 * - opts.method/headers se pasan tal cual; body siempre JSON.
 */
async function api(path, opts = {}) {
  const r = await fetch(`/api${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...opts,
    body: opts.body ? JSON.stringify(opts.body) : undefined,
  })
  if (r.status === 204) return null
  const data = await r.json().catch(() => ({}))
  if (!r.ok) throw new Error(data.detail || `HTTP ${r.status}`)
  return data
}

/** Muestra un toast temporal (éxito o error) abajo a la derecha. */
function toast(msg, err = false) {
  const t = $('#toast')
  t.textContent = msg
  t.className = err ? 'err' : ''
  t.hidden = false
  clearTimeout(t._h)
  t._h = setTimeout(() => (t.hidden = true), 5000)
}

/**
 * Formatea un valor de celda para mostrar en el grid/modal.
 * - FK resuelta -> "etiqueta (#id)".
 * - boolean -> ✓ / —.
 * - null -> ''.
 * - strings > 60 chars -> truncadas con … (el title del td muestra todo).
 */
function fmt(v) {
  if (v == null) return ''
  if (typeof v === 'object' && 'label' in v) return `${v.label} (#${v.id})`
  if (typeof v === 'boolean') return v ? '✓' : '—'
  const s = String(v)
  return s.length > 60 ? s.slice(0, 57) + '…' : s
}

/** Sonda /api/health y pinta BD/Redis en la cabecera (✓/✗). */
async function cargarHealth() {
  try {
    const h = await api('/health')
    $('#health').innerHTML =
      `<span class="${h.database === 'ok' ? 'ok' : 'fail'}">BD ${h.database === 'ok' ? '✓' : '✗'}</span>` +
      `<span class="${h.redis === 'ok' ? 'ok' : 'fail'}">Redis ${h.redis === 'ok' ? '✓' : '✗'}</span>`
  } catch { $('#health').innerHTML = '<span class="fail">API ✗</span>' }
}

// ---------------------------------------------------------------- nav
/**
 * Construye el menú lateral a partir de state.meta:
 * un <h3> por grupo (Negocio/Documentos/Integración/Auditoría) y un <a>
 * por tabla. El enlace activo recibe .active; '⚙ Utilidades' al final
 * conmuta a la vista de cuentas OIDC/sesiones de carga.
 */
function renderNav() {
  const nav = $('#nav')
  nav.innerHTML = ''
  for (const g of state.meta.grupos) {
    const h = document.createElement('h3')
    h.textContent = g
    nav.appendChild(h)
    for (const t of state.meta.tablas.filter((x) => x.grupo === g)) {
      const a = document.createElement('a')
      a.textContent = t.label
      a.dataset.tabla = t.nombre
      a.onclick = () => { state.tabla = t.nombre; state.page = 1; renderNav(); cargarRows() }
      if (state.tabla === t.nombre) a.classList.add('active')
      nav.appendChild(a)
    }
  }
  // Entrada fija '⚙ Utilidades': oculta la vista de tablas y muestra las
  // tarjetas de cuentas OIDC y sesiones de carga (PNF-01).
  const u = document.createElement('a')
  u.textContent = '⚙ Utilidades'
  u.className = 'utils'
  u.onclick = () => {
    state.tabla = null
    document.querySelectorAll('#nav a').forEach((a) => a.classList.remove('active'))
    u.classList.add('active')
    $('#vista-tablas').hidden = true
    $('#vista-utils').hidden = false
    $('#vista-consumo').hidden = true
    $('#btn-nuevo').disabled = true
  }
  nav.appendChild(u)
  // Entrada fija '◔ Consumo': vista de agregados sobre consumo_api
  // (quién consume la API, top IPs/rutas, distribución por método/nodo).
  const c = document.createElement('a')
  c.textContent = '◔ Consumo'
  c.className = 'utils'
  c.onclick = () => {
    state.tabla = null
    document.querySelectorAll('#nav a').forEach((a) => a.classList.remove('active'))
    c.classList.add('active')
    $('#vista-tablas').hidden = true
    $('#vista-utils').hidden = true
    $('#vista-consumo').hidden = false
    $('#btn-nuevo').disabled = true
    cargarConsumo()
  }
  nav.appendChild(c)
  // state._volver permite volver a la vista de tablas desde Utilidades.
  const volver = () => {
    $('#vista-tablas').hidden = false
    $('#vista-utils').hidden = true
    $('#vista-consumo').hidden = true
  }
  state._volver = volver
}

// ---------------------------------------------------------------- grid
/**
 * Carga y pinta el grid de la tabla activa.
 * - Tablas 'custom' (fotografia_archivos) usan su endpoint dedicado.
 * - El resto: GET /tables/{nombre}/rows?q=&page=&size=.
 * - Cada celda es clicable -> abre el modal de edición de esa fila.
 * - Actualiza #info (total filas), #pg-info y los botones de paginación.
 */
async function cargarRows() {
  const t = state.meta.tablas.find((x) => x.nombre === state.tabla)
  if (!t) return
  $('#vista-tablas').hidden = false
  $('#vista-utils').hidden = true
  $('#vista-consumo').hidden = true
  // '+ Nueva fila' solo si la tabla admite INSERT (insertable del meta).
  $('#btn-nuevo').disabled = !t.insertable
  const data = t.custom === 'foto_archivos'
    ? await api('/tables/fotografia_archivos/custom/foto_archivos')
    : await api(`/tables/${t.nombre}/rows?q=${encodeURIComponent(state.q)}&page=${state.page}&size=${state.size}`)
  // custom devuelve array plano; el CRUD devuelve {items,total,pages}.
  const items = Array.isArray(data) ? data : data.items
  const total = Array.isArray(data) ? data.length : data.total
  const pages = Array.isArray(data) ? 1 : data.pages

  const table = $('#grid')
  table.innerHTML = ''
  const thead = document.createElement('thead')
  const hr = document.createElement('tr')
  for (const c of t.cols) {
    const th = document.createElement('th')
    th.textContent = c.name
    hr.appendChild(th)
  }
  thead.appendChild(hr)
  table.appendChild(thead)

  const tbody = document.createElement('tbody')
  for (const row of items) {
    const tr = document.createElement('tr')
    for (const c of t.cols) {
      const td = document.createElement('td')
      td.textContent = fmt(row[c.name])
      td.title = fmt(row[c.name])   // tooltip con el valor completo
      td.onclick = () => abrirModal(t, row)
      tr.appendChild(td)
    }
    tbody.appendChild(tr)
  }
  table.appendChild(tbody)
  $('#info').textContent = `${total.toLocaleString()} filas`
  $('#pg-info').textContent = `pág. ${state.page}/${pages}`
  $('#pg-prev').disabled = state.page <= 1
  $('#pg-next').disabled = state.page >= pages
}

// ---------------------------------------------------------------- modal
/** Opciones {id,label} de una referencia FK (con caché por ref). */
async function refs(ref) {
  if (!REF_CACHE[ref]) REF_CACHE[ref] = await api(`/refs/${ref}`)
  return REF_CACHE[ref]
}

/**
 * Abre el modal de edición para una fila (o 'Nueva' si row es null).
 * - state.editing guarda {tabla, pk} para guardar/borrar.
 * - Por cada columna del meta construye el control adecuado:
 *   ro -> input readonly; bool -> checkbox; select -> <select> con options;
 *   fk -> <select> con las opciones de /api/refs/{ref}; resto -> input texto
 *   (con slicing de date/time/datetime y JSON.stringify para jsonb).
 */
async function abrirModal(t, row) {
  const esNuevo = !row
  const pk = row ? row[t.pk] : null
  // Si el pk es un objeto {id,label} (FK resuelta), usa .id.
  state.editing = { tabla: t, pk: pk && typeof pk === 'object' ? pk.id : pk }
  $('#modal-title').textContent =
    `${esNuevo ? 'Nueva' : 'Editar'} — ${t.label}`
  // El botón Eliminar solo si no es nuevo y la tabla es deletable.
  $('#modal-del').hidden = esNuevo || !t.deletable
  // Guardar deshabilitado si la tabla no tiene columnas editables.
  $('#modal-save').disabled = !t.cols.some((c) => !c.ro)
  const form = $('#modal-form')
  form.innerHTML = ''
  form.onsubmit = (e) => e.preventDefault()

  for (const c of t.cols) {
    const wrap = document.createElement('div')
    wrap.className = 'fld'
    const lab = document.createElement('label')
    lab.textContent = c.name + (c.ro ? ' 🔒' : '')
    if (c.ro) lab.classList.add('ro')
    wrap.appendChild(lab)

    const val = row ? row[c.name] : null
    let input
    if (c.ro) {
      // Columna de solo lectura: input disabled con el valor formateado.
      input = document.createElement('input')
      input.value = fmt(val)
      input.readOnly = true
    } else if (c.type === 'bool') {
      input = document.createElement('input')
      input.type = 'checkbox'
      input.className = 'bool'
      input.checked = !!val
    } else if (c.type === 'select') {
      input = document.createElement('select')
      input.innerHTML = `<option value="">—</option>` +
        c.options.map((o) => `<option ${o === val ? 'selected' : ''}>${o}</option>`).join('')
    } else if (c.type === 'fk') {
      // FK: <select> con las opciones de /api/refs/{ref}; preselecciona el id actual.
      input = document.createElement('select')
      input.innerHTML = `<option value="">—</option>`
      const ops = await refs(c.ref)
      const curId = val && typeof val === 'object' ? val.id : val
      input.innerHTML += ops.map((o) =>
        `<option value="${o.id}" ${o.id === curId ? 'selected' : ''}>${o.label}</option>`).join('')
    } else {
      // Texto/numérico/fecha/jsonb: input de texto; para jsonb se serializa.
      input = document.createElement('input')
      input.value = val == null ? '' : (typeof val === 'object' ? val.id : val)
      if (c.type === 'jsonb') input.value = JSON.stringify(val ?? '')
      if (['date', 'time'].includes(c.type) && typeof input.value === 'string')
        input.value = input.value.slice(0, c.type === 'date' ? 10 : 8)
      if (c.type === 'datetime' && typeof input.value === 'string')
        input.value = input.value.slice(0, 19)
      if (c.null && !input.value) input.value = ''
    }
    input.dataset.col = c.name
    input.dataset.type = c.type
    wrap.appendChild(input)
    form.appendChild(wrap)
  }
  $('#modal').hidden = false
}

/**
 * Lee el formulario del modal y devuelve el body para la API.
 * - Salta campos readOnly (columnas ro).
 * - bool -> checked; jsonb -> intenta JSON.parse (si falla manda string).
 * - '' -> null (NULL en BD).
 */
function leerForm() {
  const body = {}
  document.querySelectorAll('#modal-form [data-col]').forEach((el) => {
    const { col, type } = el.dataset
    if (el.readOnly) return
    let v = type === 'bool' ? el.checked : el.value
    if (type === 'jsonb' && v) { try { v = JSON.parse(v) } catch { /* manda string */ } }
    body[col] = v === '' ? null : v
  })
  return body
}

/** POST (nuevo) o PUT (edición) según pk; recarga el grid tras guardar. */
async function guardarModal(t, pk) {
  const body = leerForm()
  try {
    if (pk == null) await api(`/tables/${t.nombre}/rows`, { method: 'POST', body })
    else await api(`/tables/${t.nombre}/rows/${pk}`, { method: 'PUT', body })
    toast('Guardado')
    $('#modal').hidden = true
    cargarRows()
  } catch (e) { toast(e.message, true) }
}

/** DELETE con confirmación; 204 -> recarga el grid. */
async function borrarModal(t, pk) {
  if (!confirm(`¿Eliminar fila ${pk} de ${t.label}?`)) return
  try {
    await api(`/tables/${t.nombre}/rows/${pk}`, { method: 'DELETE' })
    toast('Eliminada')
    $('#modal').hidden = true
    cargarRows()
  } catch (e) { toast(e.message, true) }
}

// ---------------------------------------------------------------- consumo
/**
 * Vista '◔ Consumo': agregados de GET /api/consumo/resumen (top IPs,
 * top rutas, por método/nodo/status, serie por hora) más las últimas 50
 * peticiones de consumo_api en bruto. Se recarga al cambiar la ventana
 * de horas o con el botón ↻.
 */
async function cargarConsumo() {
  const horas = $('#consumo-horas').value
  try {
    const [r, data] = await Promise.all([
      api(`/consumo/resumen?horas=${horas}`),
      api('/tables/consumo_api/rows?size=50'),
    ])
    // KPIs principales de la ventana seleccionada.
    $('#consumo-kpis').innerHTML =
      `<div class="kpi"><b>${r.total.toLocaleString()}</b><span>peticiones</span></div>` +
      `<div class="kpi"><b>${r.ips}</b><span>IPs distintas</span></div>` +
      `<div class="kpi"><b>${r.rutas}</b><span>rutas distintas</span></div>`

    // Tabla mini genérica: headers + filas ya renderizadas como <td>.
    const mini = (heads, rows) => rows.length
      ? `<table class="mini"><tr>${heads.map((h) => `<th>${h}</th>`).join('')}</tr>` +
        rows.map((cells) => `<tr>${cells.map((c) => `<td>${c ?? '—'}</td>`).join('')}</tr>`).join('') +
        '</table>'
      : '<p class="muted">Sin datos en la ventana.</p>'

    $('#consumo-metodos').innerHTML = mini(['método', 'n'],
      r.por_metodo.map((x) => [x.metodo, x.n]))
    $('#consumo-nodos').innerHTML = mini(['nodo', 'n'],
      r.por_nodo.map((x) => [x.node_id, x.n]))
    $('#consumo-status').innerHTML = mini(['status', 'n'],
      r.por_status.map((x) => [x.status, x.n]))
    // Serie por hora: solo las últimas 24 cubetas para no inundar la tarjeta.
    $('#consumo-serie').innerHTML = mini(['hora', 'n'],
      r.serie_hora.slice(-24).map((x) => [x.hora.slice(5, 16).replace('T', ' '), x.n]))
    $('#consumo-ips').innerHTML = mini(['ip', 'n', 'rutas', 'última'],
      r.top_ips.map((x) => [x.ip ?? '—', x.n, x.rutas, (x.ultima || '').slice(5, 16).replace('T', ' ')]))
    $('#consumo-rutas').innerHTML = mini(['método', 'ruta', 'n', 'errores', 'ms medio'],
      r.top_rutas.map((x) => [x.metodo, `<code>${x.ruta}</code>`, x.n, x.errores, x.duracion_media_ms]))

    // Últimas peticiones en bruto (orden pk DESC = más recientes primero).
    // esc() porque user_agent/ruta vienen del cliente y van a innerHTML.
    const esc = (s) => String(s).replace(/[&<>"']/g,
      (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]))
    const cols = ['creado_en', 'node_id', 'metodo', 'ruta', 'status', 'duracion_ms', 'ip_origen', 'user_agent']
    const table = $('#consumo-grid')
    table.innerHTML =
      `<thead><tr>${cols.map((c) => `<th>${c}</th>`).join('')}</tr></thead>` +
      `<tbody>${data.items.map((row) =>
        `<tr>${cols.map((c) => {
          const v = esc(fmt(row[c]))
          return `<td title="${v}">${v}</td>`
        }).join('')}</tr>`).join('')}</tbody>`
  } catch (e) {
    toast(`Consumo no disponible: ${e.message}`, true)
  }
}

// ---------------------------------------------------------------- utilidades
/**
 * Lista los usuarios oidc.* del IdP y su estado de cuenta en la BD.
 * Pinta una tabla mini con username, sub (truncado), rol esperado,
 * titular sugerido y badge de cuenta (rol / inactiva / sin cuenta).
 */
async function pintarOidc() {
  const out = $('#oidc-out')
  out.innerHTML = '<p class="muted">Consultando…</p>'
  try {
    const users = await api('/util/oidc/users')
    if (!users.length) { out.innerHTML = '<p class="muted">Sin usuarios oidc.* en el IdP.</p>'; return }
    out.innerHTML = '<table class="mini"><tr><th>username</th><th>sub</th><th>rol esperado</th><th>titular</th><th>cuenta</th></tr>' +
      users.map((u) => `<tr><td>${u.username}</td><td class="muted">${u.sub.slice(0, 8)}…</td>` +
        `<td>${u.rol_idp ?? '—'}</td><td>${u.titular_sugerido ?? '—'}</td>` +
        `<td>${u.cuenta ? `<span class="badge ${u.cuenta.activa ? '' : 'off'}">${u.cuenta.rol}${u.cuenta.activa ? '' : ' (inactiva)'}</span>` : '<span class="badge off">sin cuenta</span>'}</td></tr>`).join('') +
      '</table>'
  } catch (e) { out.innerHTML = `<p class="muted">${e.message}</p>` }
}

// ---------------------------------------------------------------- init
/**
 * Arranque de la SPA:
 * 1) GET /api/meta -> state.meta (esquema de tablas/grupos).
 * 2) Llena el <select> de roles del alta manual de cuentas.
 * 3) renderNav + selecciona la primera tabla + cargarHealth + cargarRows.
 * 4) Cablea eventos: búsqueda con debounce 350 ms, refresh, paginación,
 *    nuevo, modal (cancel/save/del) y las 3 utilidades (OIDC list/sync,
 *    cuenta manual, sesiones de carga).
 */
async function init() {
  state.meta = await api('/meta')
  const roles = ['ESTUDIANTE', 'DOCENTE', 'EMPLEADO', 'ENCARGADO', 'ADMINISTRADOR']
  $('#cuenta-rol').innerHTML = roles.map((r) => `<option>${r}</option>`).join('')
  renderNav()
  state.tabla = state.meta.tablas[0].nombre
  document.querySelector(`#nav a[data-tabla="${state.tabla}"]`).classList.add('active')
  cargarHealth()
  cargarRows()

  // Buscador con debounce: espera 350 ms tras la última tecla.
  $('#q').addEventListener('input', (e) => {
    clearTimeout(e.target._h)
    e.target._h = setTimeout(() => { state.q = e.target.value; state.page = 1; cargarRows() }, 350)
  })
  $('#btn-refresh').onclick = () => { cargarHealth(); cargarRows() }
  $('#pg-prev').onclick = () => { if (state.page > 1) { state.page--; cargarRows() } }
  $('#pg-next').onclick = () => { state.page++; cargarRows() }
  $('#btn-nuevo').onclick = () => abrirModal(state.meta.tablas.find((x) => x.nombre === state.tabla), null)

  // Modal: cancelar cierra; guardar/borrar delegan en state.editing.
  $('#modal-cancel').onclick = () => ($('#modal').hidden = true)
  $('#modal-save').onclick = () => guardarModal(state.editing.tabla, state.editing.pk)
  $('#modal-del').onclick = () => borrarModal(state.editing.tabla, state.editing.pk)

  // Utilidades OIDC: listar usuarios del IdP, sincronizar cuentas y alta manual.
  $('#btn-oidc-list').onclick = pintarOidc
  $('#btn-oidc-sync').onclick = async () => {
    try {
      const r = await api('/util/oidc/sync', { method: 'POST' })
      toast(`Sync: ${r.creadas.length} creadas, ${r.actualizadas.length} actualizadas, ${r.omitidas.length} omitidas`)
      pintarOidc()
    } catch (e) { toast(e.message, true) }
  }
  $('#btn-cuenta-add').onclick = async () => {
    try {
      await api('/util/cuentas', {
        method: 'POST',
        body: { sub: $('#cuenta-sub').value.trim(), rol: $('#cuenta-rol').value,
                titular_identificador: $('#cuenta-titular').value.trim() || null },
      })
      toast('Cuenta creada'); pintarOidc()
    } catch (e) { toast(e.message, true) }
  }
  // Vista de consumo: select de ventana y botón de refresco.
  $('#consumo-horas').onchange = cargarConsumo
  $('#btn-consumo-refresh').onclick = cargarConsumo

  // Utilidad PNF-01: genera tokens.json con sesiones Redis para k6.
  $('#btn-load-sessions').onclick = async () => {
    try {
      const r = await api('/util/load_sessions', {
        method: 'POST',
        body: { ttl_horas: parseInt($('#load-ttl').value) || 8 },
      })
      $('#load-out').innerHTML =
        `<p class="muted">✔ ${r.sesiones} sesiones creadas (TTL ${r.ttl_horas} h) → <code>${r.archivo}</code></p>` +
        `<p class="muted">Ejecutar: <code>k6 run -e BASE_URL=https://localhost:9443 tests/load/pnf01_concurrencia.js</code></p>`
      toast('tokens.json generado')
    } catch (e) { toast(e.message, true) }
  }
}

init().catch((e) => { document.body.innerHTML = `<p style="padding:2rem">Monitor no disponible: ${e.message}</p>` })
