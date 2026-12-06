// axe-movil.func.js — Auditoría axe en viewport móvil (390×844).
//
// Complementa a axe-vistas.func.js: aquí el foco son los componentes que
// SOLO existen en móvil — la bottomnav, el sheet "Más" y el catálogo /ui
// en pantallas chicas, donde es más fácil romper ARIA/contraste/foco.
//
// Puntos auditados:
//   - inicio_movil: dashboard tras login en viewport teléfono.
//   - mas_abierto:  bottomnav + .mas-sheet desplegado (menú secundario).
//   - catalogo_ui:  /?vista=ui con rol de personal (solo staff lo ve).
//
// Mismo mecanismo que axe-vistas: inyecta axe-core por CDN (run.mjs lo
// sirve local), corre axe.run y devuelve violaciones por punto. El umbral
// critical/serious lo aplica run.mjs.
async (page) => {
  const browser = page.context().browser()
  const ctx = await browser.newContext({ serviceWorkers: 'block', viewport: { width: 390, height: 844 } })
  const p = await ctx.newPage()
  const state = { logueado: false, rol: 'USUARIO' }
  const json = (r, d, s = 200) => r.fulfill({ status: s, contentType: 'application/json', body: JSON.stringify(d) })
  // Mock mínimo: endpoints que consultan las vistas del flujo móvil.
  await p.route('**/api/v1/**', (route) => {
    const path = new URL(route.request().url()).pathname.replace('/api/v1', '')
    const m = route.request().method()
    if (path === '/info') return json(route, { node_id: 'app1', app_entorno: 'PRODUCCION' })
    if (path === '/sesion' && m === 'POST') { state.logueado = true; return json(route, { rol: 'USUARIO', expira_en: 1 }, 201) }
    if (path === '/sesion/actual') return state.logueado ? json(route, { sub: 't', rol: state.rol, titular_id: 7, cuenta_activa: true }) : json(route, { error_code: 'X', mensaje: 'x' }, 401)
    if (path === '/sesion/cierre') { state.logueado = false; return json(route, { ok: true }) }
    if (path === '/mi-expediente') return json(route, { id: 7, nombre_completo: 'María López', datos_academicos: {} })
    if (path === '/mi-solvencia') return json(route, { solvencia: { disponible: true, solvente: true, rubros: [] }, multas: { disponible: true, solvente: true, multas: [] } })
    return json(route, { items: [], total: 0 })
  })
  // Audita el DOM actual y devuelve las violaciones (mismo formato que
  // axe-vistas para que run.mjs las procese igual).
  const auditar = async (nombre) => {
    await p.addScriptTag({ url: 'https://cdnjs.cloudflare.com/ajax/libs/axe-core/4.10.2/axe.min.js' })
    const r = await p.evaluate(async () => {
      const res = await window.axe.run(document, { resultTypes: ['violations'] })
      return res.violations.map((v) => ({ id: v.id, impact: v.impact, nodes: v.nodes.length }))
    })
    return [nombre, r]
  }
  const out = {}
  // Login + dashboard en móvil.
  await p.goto('http://localhost:4173/', { waitUntil: 'domcontentloaded' })
  await p.waitForSelector('#login-code')
  await p.fill('#login-code', 'ST24001')
  await p.click('button:has-text("Continuar")')
  await p.waitForSelector('.bottomnav')
  await p.waitForTimeout(900)
  out.inicio_movil = (await auditar('inicio'))[1]
  // Abrir "Más" y auditar el sheet desplegado.
  await p.locator('.bottomnav-item:has-text("Más")').click()
  await p.waitForTimeout(400)
  out.mas_abierto = (await auditar('mas'))[1]
  await p.keyboard.press('Escape')
  // Catálogo /ui: solo personal -> forzar rol ENCARGADO antes de navegar.
  state.rol = 'ENCARGADO'
  await p.goto('http://localhost:4173/?vista=ui', { waitUntil: 'domcontentloaded' })
  await p.waitForSelector('.uicat')
  out.catalogo_ui = (await auditar('ui'))[1]
  await ctx.close()
  return out
}
