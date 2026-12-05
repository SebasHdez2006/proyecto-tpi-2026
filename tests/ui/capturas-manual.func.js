// Capturas del nuevo diseño para docs/manuales/usuario.md
async (page) => {
  const browser = page.context().browser()
  const ctx = await browser.newContext({ serviceWorkers: 'block', viewport: { width: 1280, height: 900 } })
  const p = await ctx.newPage()
  const state = { rol: 'USUARIO', titular_id: 7, logueado: false }
  const TITULAR = { id: 7, identificador: 'ST24001', nombre_completo: 'María Fernanda López', tipo: 'ESTUDIANTE', estado: 'ACTIVO', facultad_codigo: 'FIA', escuela_codigo: 'IMI', carrera_codigo: 'IMB', telefono: '7777-1234', correo: 'maria@ues.edu.sv' }
  const DATOS = { calidad: 'EGRESADO', cum: 8.4, carrera_finalizada: true, cuota_mensual: 25 }
  const CARNE = { id: 3, codigo: 'CAR-2026-000123', titular_id: 7, titular: TITULAR.nombre_completo, identificador: 'ST24001', fotografia_id: 11, tipo_tramite: 'EMISION', estado: 'EMITIDO', fecha_emision: '2026-01-15T10:00:00', fecha_vencimiento: '2027-01-15', monto_derecho: 15, datos_qr: { v: 1, c: 'CAR-2026-000123', f: '2027-01-15' } }
  const FRANJAS = [
    { id: 1, fecha: '2026-02-10', hora_inicio: '08:00', hora_fin: '09:00', cupo_max: 4, cupos_ocupados: 1, disponibles: 3 },
    { id: 2, fecha: '2026-02-10', hora_inicio: '09:00', hora_fin: '10:00', cupo_max: 4, cupos_ocupados: 4, disponibles: 0 },
    { id: 3, fecha: '2026-02-11', hora_inicio: '08:00', hora_fin: '09:00', cupo_max: 4, cupos_ocupados: 0, disponibles: 4 },
  ]
  const CITAS = [{ id: 9, titular_id: 7, franja_id: 3, estado: 'CONFIRMADA', comprobante: 'CITA-9F3K2', solicitada_en: '2026-02-01T12:00:00' }]
  const FOTOS = [{ id: 11, titular_id: 7, formato: 'JPG', tamano_bytes: 120000, origen: 'SUBIDA', estado: 'CONFIRMADA', es_activa: true }]
  const PNG = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==', 'base64')
  const json = (r, d, s = 200) => r.fulfill({ status: s, contentType: 'application/json', body: JSON.stringify(d) })
  await p.route('**/api/v1/**', (route) => {
    const path = new URL(route.request().url()).pathname.replace('/api/v1', '')
    const m = route.request().method()
    if (path === '/info') return json(route, { node_id: 'app2', app_entorno: 'PRUEBAS' })
    if (path === '/sesion' && m === 'POST') { state.logueado = true; state.rol = JSON.parse(route.request().postData() || '{}').__rol || state.rol; return json(route, { rol: state.rol, expira_en: 1 }, 201) }
    if (path === '/sesion/actual') return state.logueado ? json(route, { sub: 't', rol: state.rol, titular_id: state.titular_id, cuenta_activa: true }) : json(route, { error_code: 'X', mensaje: 'x' }, 401)
    if (path === '/sesion/cierre') { state.logueado = false; return json(route, { ok: true }) }
    if (path === '/mi-expediente') return json(route, { ...TITULAR, datos_academicos: DATOS, campos_editables: ['telefono', 'correo', 'direccion'] })
    if (path === '/mi-expediente/contacto') return json(route, { ...TITULAR })
    if (path === '/mi-solvencia') return json(route, { solvencia: { disponible: true, solvente: true, rubros: [] }, multas: { disponible: true, solvente: true, multas: [] } })
    if (path.match(/^\/titulares\/\d+\/carne$/)) return json(route, CARNE)
    if (path.match(/^\/titulares\/\d+\/carta$/)) return json(route, { error_code: 'X', mensaje: 'x' }, 404)
    if (path.match(/^\/titulares\/\d+\/fotografias$/)) return json(route, { items: FOTOS })
    if (path === '/citas') return json(route, { items: CITAS })
    if (path === '/citas/franjas') return json(route, { items: FRANJAS })
    if (path.match(/^\/fotografias\/\d+\/contenido$/)) return route.fulfill({ status: 200, contentType: 'image/png', body: PNG })
    if (path === '/titulares') return json(route, { items: [TITULAR], total: 1 })
    if (path === '/catalogos/adscripciones') return json(route, { items: [] })
    if (path === '/fotografias/pendientes') return json(route, { items: [] })
    if (path === '/salud') return json(route, { estado: 'OK' })
    if (path === '/health') return json(route, { status: 'ok', checks: { redis: 'ok', database: 'ok' } })
    if (path === '/entorno') return json(route, { app_entorno: 'PRUEBAS', node_id: 'app2', auth: { modo: 'STUB' }, integraciones: {} })
    if (path === '/bitacora') return json(route, { items: [], total: 0 })
    return json(route, { items: [], total: 0 })
  })

  // Login
  await p.goto('http://localhost:4173/', { waitUntil: 'domcontentloaded' })
  await p.waitForSelector('#login-code')
  await p.screenshot({ path: 'docs/img/01-login.png' })
  await p.fill('#login-code', 'ST24001')
  await p.click('button:has-text("Continuar")')
  await p.waitForSelector('.appbar')
  await p.waitForTimeout(1200)
  await p.screenshot({ path: 'docs/img/02-inicio.png' })

  // Carné
  await p.locator('button.nav-link:has-text("Mi carné")').first().click()
  await p.waitForTimeout(900)
  await p.screenshot({ path: 'docs/img/03-carnet.png' })

  // Citas
  await p.locator('button.nav-link:has-text("Citas")').first().click()
  await p.waitForTimeout(800)
  await p.screenshot({ path: 'docs/img/04-citas.png' })

  // Móvil: inicio + barra inferior + panel Más
  await p.setViewportSize({ width: 390, height: 844 })
  await p.locator('.bottomnav-item:has-text("Inicio")').click()
  await p.waitForTimeout(600)
  await p.screenshot({ path: 'docs/img/05-movil-inicio.png' })
  await p.locator('.bottomnav-item:has-text("Más")').click()
  await p.waitForTimeout(400)
  await p.screenshot({ path: 'docs/img/06-movil-mas.png' })
  await p.keyboard.press('Escape')

  // Staff: generar carné con preview
  await p.setViewportSize({ width: 1280, height: 900 })
  await p.click('button:has-text("Salir")')
  await p.waitForSelector('#login-code')
  state.rol = 'ENCARGADO'; state.titular_id = null
  await p.fill('#login-code', 'encargado_test')
  await p.click('button:has-text("Continuar")')
  await p.waitForSelector('.appbar')
  await p.waitForTimeout(1000)
  await p.locator('button.nav-link:has-text("Generar carné")').first().click()
  await p.waitForTimeout(500)
  await p.fill('#selector-titular-busqueda', 'ST24001')
  await p.click('button[type="submit"]:has-text("Buscar")')
  await p.waitForTimeout(800)
  const btn = p.locator('.list-group-item button').first()
  if (await btn.count()) { await btn.click(); await p.waitForTimeout(1000) }
  await p.screenshot({ path: 'docs/img/07-generar-carne.png' })

  await ctx.close()
  return 'capturas OK'
}
