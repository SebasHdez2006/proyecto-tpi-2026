// Verifica la barra inferior móvil + panel "Más" + catálogo /ui.
async (page) => {
  const errores = []
  const resumen = { pasos: [], errores }
  const browser = page.context().browser()
  const ctx = await browser.newContext({ serviceWorkers: 'block', viewport: { width: 390, height: 844 } })
  const p = await ctx.newPage()
  p.on('pageerror', (e) => errores.push(`pageerror: ${e.message}`))

  const state = { logueado: false, rol: 'USUARIO' }
  const json = (route, data, status = 200) =>
    route.fulfill({ status, contentType: 'application/json', body: JSON.stringify(data) })
  await p.route('**/api/v1/**', async (route) => {
    const path = new URL(route.request().url()).pathname.replace('/api/v1', '')
    const method = route.request().method()
    if (path === '/info') return json(route, { node_id: 'app1', app_entorno: 'PRODUCCION' })
    if (path === '/mi-solvencia') return json(route, { solvencia: { disponible: true, solvente: true, rubros: [] }, multas: { disponible: true, solvente: true, multas: [] } })
    if (path === '/mi-expediente') return json(route, { id: 7, identificador: 'ST24001', nombre_completo: 'María López', tipo: 'ESTUDIANTE', estado: 'ACTIVO', datos_academicos: {} })
    if (path === '/titulares/7/carne') return json(route, { id: 3, codigo: 'CAR-1', titular: 'María López', identificador: 'ST24001', fotografia_id: null, tipo_tramite: 'EMISION', estado: 'EMITIDO', fecha_emision: '2026-01-15', fecha_vencimiento: '2027-01-15', datos_qr: null })
    if (path === '/titulares/7/fotografias') return json(route, { items: [] })
    if (path === '/titulares/7/carta') return json(route, { error_code: 'ERR_NO_ENCONTRADO', mensaje: 'x' }, 404)
    if (path === '/citas') return json(route, { items: [] })
    if (path === '/citas/franjas') return json(route, { items: [] })
    if (path === '/sesion' && method === 'POST') { state.logueado = true; return json(route, { rol: 'USUARIO', expira_en: 1 }, 201) }
    if (path === '/sesion/actual') {
      if (!state.logueado) return json(route, { error_code: 'ERR_NO_AUTENTICADO', mensaje: 'Sin sesión' }, 401)
      return json(route, { sub: 't', rol: state.rol, titular_id: 7, cuenta_activa: true })
    }
    if (path === '/sesion/cierre') { state.logueado = false; return json(route, { ok: true }) }
    if (path === '/sesion/renovar') return json(route, { ok: true })
    return json(route, { items: [], total: 0 })
  })

  await p.goto('http://localhost:4173/', { waitUntil: 'domcontentloaded' })
  await p.waitForSelector('#login-code', { timeout: 10000 })
  await p.fill('#login-code', 'ST24001')
  await p.click('button:has-text("Continuar")')
  await p.waitForSelector('.appbar', { timeout: 10000 })
  await p.waitForTimeout(900)

  // Barra inferior visible en móvil, pills ocultas
  resumen.bottomnav_visible = await p.locator('.bottomnav').isVisible()
  resumen.pills_ocultas = !(await p.locator('.nav-scroll').isVisible())
  const items = await p.locator('.bottomnav-item').allTextContents()
  resumen.bottomnav_items = items.map((t) => t.trim())

  // Ir a "Mi carné" por la barra inferior
  await p.locator('.bottomnav-item:has-text("Mi carné")').click()
  await p.waitForTimeout(700)
  resumen.carnet_titulo = (await p.locator('.panel-title').first().textContent().catch(() => '')).trim()

  // Abrir "Más"
  await p.locator('.bottomnav-item:has-text("Más")').click()
  await p.waitForTimeout(400)
  resumen.mas_sheet = await p.locator('.mas-sheet').isVisible()
  const masItems = await p.locator('.mas-item').allTextContents()
  resumen.mas_items = masItems.map((t) => t.trim())
  await p.screenshot({ path: 'tests/ui/screenshots/movil-mas.png' })

  // Elegir "Mi expediente" desde Más
  await p.locator('.mas-item:has-text("Mi expediente")').click()
  await p.waitForTimeout(700)
  resumen.tras_mas = await p.locator('.mas-sheet').count() === 0 ? 'cierra y navega' : 'sigue abierto'
  resumen.expediente_titulo = (await p.locator('.panel-title').first().textContent().catch(() => '')).trim()

  // Escape cierra el sheet
  await p.locator('.bottomnav-item:has-text("Más")').click()
  await p.waitForTimeout(300)
  await p.keyboard.press('Escape')
  await p.waitForTimeout(300)
  resumen.escape_cierra = (await p.locator('.mas-sheet').count()) === 0 ? 'sí' : 'no'

  // Catálogo /ui
  state.rol = 'ENCARGADO' // el catálogo /ui solo se muestra a personal
  await p.goto('http://localhost:4173/?vista=ui', { waitUntil: 'domcontentloaded' })
  await p.waitForSelector('.uicat', { timeout: 10000 })
  resumen.ui_secciones = await p.locator('.uicat-seccion').count()
  resumen.ui_h1 = (await p.locator('h1').first().textContent().catch(() => '')).trim()
  await p.screenshot({ path: 'tests/ui/screenshots/catalogo-ui.png', fullPage: false })

  // Desktop: barra inferior oculta, pills visibles
  await p.setViewportSize({ width: 1280, height: 900 })
  await p.waitForTimeout(400)
  resumen.desktop_bottomnav_oculta = !(await p.locator('.bottomnav').isVisible())
  resumen.desktop_pills = await p.locator('.nav-scroll').isVisible()

  await ctx.close()
  return resumen
}
