/* Monitor TPI115 — SPA vanilla. Consume /api/* del propio monitor. */
const $ = (s) => document.querySelector(s)
const state = { meta: null, tabla: null, page: 1, size: 50, q: '', sort: null }
const REF_CACHE = {}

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

function toast(msg, err = false) {
  const t = $('#toast')
  t.textContent = msg
  t.className = err ? 'err' : ''
  t.hidden = false
  clearTimeout(t._h)
  t._h = setTimeout(() => (t.hidden = true), 5000)
}

function fmt(v) {
  if (v == null) return ''
  if (typeof v === 'object' && 'label' in v) return `${v.label} (#${v.id})`
  if (typeof v === 'boolean') return v ? '✓' : '—'
  const s = String(v)
  return s.length > 60 ? s.slice(0, 57) + '…' : s
}

async function cargarHealth() {
  try {
    const h = await api('/health')
    $('#health').innerHTML =
      `<span class="${h.database === 'ok' ? 'ok' : 'fail'}">BD ${h.database === 'ok' ? '✓' : '✗'}</span>` +
      `<span class="${h.redis === 'ok' ? 'ok' : 'fail'}">Redis ${h.redis === 'ok' ? '✓' : '✗'}</span>`
  } catch { $('#health').innerHTML = '<span class="fail">API ✗</span>' }
}

// ---------------------------------------------------------------- nav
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
  const u = document.createElement('a')
  u.textContent = '⚙ Utilidades'
  u.className = 'utils'
  u.onclick = () => {
    state.tabla = null
    document.querySelectorAll('#nav a').forEach((a) => a.classList.remove('active'))
    u.classList.add('active')
    $('#vista-tablas').hidden = true
    $('#vista-utils').hidden = false
    $('#btn-nuevo').disabled = true
  }
  nav.appendChild(u)
  const volver = () => {
    $('#vista-tablas').hidden = false
    $('#vista-utils').hidden = true
  }
  state._volver = volver
}

// ---------------------------------------------------------------- grid
async function cargarRows() {
  const t = state.meta.tablas.find((x) => x.nombre === state.tabla)
  if (!t) return
  $('#vista-tablas').hidden = false
  $('#vista-utils').hidden = true
  $('#btn-nuevo').disabled = !t.insertable
  const data = t.custom === 'foto_archivos'
    ? await api('/tables/fotografia_archivos/custom/foto_archivos')
    : await api(`/tables/${t.nombre}/rows?q=${encodeURIComponent(state.q)}&page=${state.page}&size=${state.size}`)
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
      td.title = fmt(row[c.name])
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
async function refs(ref) {
  if (!REF_CACHE[ref]) REF_CACHE[ref] = await api(`/refs/${ref}`)
  return REF_CACHE[ref]
}

async function abrirModal(t, row) {
  const esNuevo = !row
  const pk = row ? row[t.pk] : null
  state.editing = { tabla: t, pk: pk && typeof pk === 'object' ? pk.id : pk }
  $('#modal-title').textContent =
    `${esNuevo ? 'Nueva' : 'Editar'} — ${t.label}`
  $('#modal-del').hidden = esNuevo || !t.deletable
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
      input = document.createElement('select')
      input.innerHTML = `<option value="">—</option>`
      const ops = await refs(c.ref)
      const curId = val && typeof val === 'object' ? val.id : val
      input.innerHTML += ops.map((o) =>
        `<option value="${o.id}" ${o.id === curId ? 'selected' : ''}>${o.label}</option>`).join('')
    } else {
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

async function borrarModal(t, pk) {
  if (!confirm(`¿Eliminar fila ${pk} de ${t.label}?`)) return
  try {
    await api(`/tables/${t.nombre}/rows/${pk}`, { method: 'DELETE' })
    toast('Eliminada')
    $('#modal').hidden = true
    cargarRows()
  } catch (e) { toast(e.message, true) }
}

// ---------------------------------------------------------------- utilidades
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
async function init() {
  state.meta = await api('/meta')
  const roles = ['ESTUDIANTE', 'DOCENTE', 'EMPLEADO', 'ENCARGADO', 'ADMINISTRADOR']
  $('#cuenta-rol').innerHTML = roles.map((r) => `<option>${r}</option>`).join('')
  renderNav()
  state.tabla = state.meta.tablas[0].nombre
  document.querySelector(`#nav a[data-tabla="${state.tabla}"]`).classList.add('active')
  cargarHealth()
  cargarRows()

  $('#q').addEventListener('input', (e) => {
    clearTimeout(e.target._h)
    e.target._h = setTimeout(() => { state.q = e.target.value; state.page = 1; cargarRows() }, 350)
  })
  $('#btn-refresh').onclick = () => { cargarHealth(); cargarRows() }
  $('#pg-prev').onclick = () => { if (state.page > 1) { state.page--; cargarRows() } }
  $('#pg-next').onclick = () => { state.page++; cargarRows() }
  $('#btn-nuevo').onclick = () => abrirModal(state.meta.tablas.find((x) => x.nombre === state.tabla), null)

  $('#modal-cancel').onclick = () => ($('#modal').hidden = true)
  $('#modal-save').onclick = () => guardarModal(state.editing.tabla, state.editing.pk)
  $('#modal-del').onclick = () => borrarModal(state.editing.tabla, state.editing.pk)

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
