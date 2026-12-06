// axe-vistas.func.js — Auditoría de accesibilidad WCAG 2.x con axe-core.
//
// Qué hace: por cada vista clave del rol USUARIO (login, inicio, expediente,
// foto, carné, citas, carta) inyecta axe.min.js desde el CDN de cdnjs,
// ejecuta `axe.run(document)` y recoge SOLO las violaciones
// ({id, impact, nodes, help}). Devuelve `resultados[vista] = [violaciones]`.
//
// Por qué axe y no solo contraste: axe cubre toda la WCAG 2.xAA automatizable
// (roles ARIA, nombres accesibles, contraste, foco, landmarks, etc.). El
// chequeo de contraste de tokens está aparte en contraste.mjs (más fino,
// sobre los valores hex del tema).
//
// Nota sobre el CDN: run.mjs intercepta la URL de cdnjs y sirve la copia
// local de node_modules/axe-core, así la regresión no depende de internet.
// Bajo MCP (browser_run_code) sí sale a la red — si falla la descarga,
// addScriptTag lanza y la suite se marca con excepción.
//
// Los umbrales de fallo (critical/serious) los aplica run.mjs sobre el
// resumen devuelto; aquí solo se recolectan las violaciones.
async (page) => {
  const browser = page.context().browser()
  const ctx = await browser.newContext({ serviceWorkers: 'block', viewport: { width: 1280, height: 900 } })
  const p = await ctx.newPage()

  // Estado de sesión del mock (mismo patrón que e2e-vistas.func.js).
  const state = { rol: 'USUARIO', titular_id: 7, logueado: false }
  const TITULAR = { id: 7, identificador: 'ST24001', nombre_completo: 'María Fernanda López', tipo: 'ESTUDIANTE', estado: 'ACTIVO', facultad_codigo: 'FIA' }
  const CARNE = { id: 3, codigo: 'CAR-2026-000123', titular_id: 7, titular: TITULAR.nombre_completo, identificador: 'ST24001', fotografia_id: 11, tipo_tramite: 'EMISION', estado: 'EMITIDO', fecha_emision: '2026-01-15T10:00:00', fecha_vencimiento: '2027-01-15', monto_derecho: 15, datos_qr: null }
  const json = (route, data, status = 200) => route.fulfill({ status, contentType: 'application/json', body: JSON.stringify(data) })
  const PNG = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==', 'base64')

  // Mock mínimo: los endpoints que las vistas del rol USUARIO consultan.
  // /sesion/actual devuelve 401 hasta que state.logueado sea true (login).
  await p.route('**/api/v1/**', (route) => {
    const path = new URL(route.request().url()).pathname.replace('/api/v1', '')
    const method = route.request().method()
    if (path === '/info') return json(route, { node_id: 'app1', app_entorno: 'DESARROLLO' })
    if (path === '/sesion' && method === 'POST') { state.logueado = true; return json(route, { rol: state.rol }, 201) }
    if (path === '/sesion/actual') return state.logueado ? json(route, { sub: 's', rol: state.rol, titular_id: state.titular_id, cuenta_activa: true }) : json(route, { error_code: 'X', mensaje: 'x' }, 401)
    if (path === '/sesion/cierre') { state.logueado = false; return json(route, { ok: true }) }
    if (path === '/mi-expediente') return json(route, { ...TITULAR, datos_academicos: { calidad: 'EGRESADO', cum: 8.4, carrera_finalizada: true, cuota_mensual: 25 } })
    if (path === '/mi-expediente/contacto') return json(route, { ...TITULAR })
    if (path === '/mi-solvencia') return json(route, { solvencia: { disponible: true, solvente: true, rubros: [] }, multas: { disponible: true, solvente: true, multas: [] } })
    if (path.match(/^\/titulares\/\d+\/carne$/)) return json(route, CARNE)
    if (path.match(/^\/titulares\/\d+\/carta$/)) return json(route, { error_code: 'X', mensaje: 'x' }, 404)
    if (path.match(/^\/titulares\/\d+\/fotografias$/)) return json(route, { items: [{ id: 11, formato: 'JPG', tamano_bytes: 120000, origen: 'SUBIDA', estado: 'CONFIRMADA', es_activa: true }] })
    if (path === '/citas') return json(route, { items: [{ id: 9, titular_id: 7, franja_id: 3, estado: 'CONFIRMADA', comprobante: 'CITA-9F3K2' }] })
    if (path === '/citas/franjas') return json(route, { items: [{ id: 3, fecha: '2026-02-11', hora_inicio: '08:00', hora_fin: '09:00', cupo_max: 4, cupos_ocupados: 0, disponibles: 4 }] })
    if (path.match(/^\/fotografias\/\d+\/contenido$/)) return route.fulfill({ status: 200, contentType: 'image/png', body: PNG })
    if (path === '/fotografias/pendientes') return json(route, { items: [] })
    if (path === '/titulares') return json(route, { items: [TITULAR], total: 1 })
    if (path === '/salud') return json(route, { estado: 'OK' })
    if (path === '/health') return json(route, { status: 'ok', checks: { redis: 'ok', database: 'ok' } })
    if (path === '/entorno') return json(route, { app_entorno: 'DESARROLLO' })
    if (path === '/bitacora') return json(route, { items: [], total: 0 })
    return json(route, { error_code: 'ERR_NO_ENCONTRADO', mensaje: 'mock ' + path }, 404)
  })

  const resultados = {}
  // Inyecta axe (una vez por página; addScriptTag es idempotente en la
  // práctica porque axe.run se ejecuta sobre el DOM actual cada vez) y corre
  // el análisis. resultTypes:['violations'] omite passes/incomplete para
  // mantener el resumen compacto.
  const auditar = async (nombre) => {
    await p.addScriptTag({ url: 'https://cdnjs.cloudflare.com/ajax/libs/axe-core/4.10.2/axe.min.js' })
    const r = await p.evaluate(async () => {
      const res = await window.axe.run(document, { resultTypes: ['violations'] })
      return res.violations.map((v) => ({ id: v.id, impact: v.impact, nodes: v.nodes.length, help: v.help }))
    })
    resultados[nombre] = r
  }

  // Login (pantalla sin sesión): audita el formulario #login-code.
  await p.goto('http://localhost:4173/', { waitUntil: 'domcontentloaded' })
  await p.waitForSelector('#login-code')
  await auditar('login')

  // Dashboard estudiante: tras login con rol USUARIO y titular 7.
  state.rol = 'USUARIO'; state.titular_id = 7
  await p.fill('#login-code', 'ST24001')
  await p.click('button:has-text("Continuar")')
  await p.waitForSelector('.appbar')
  await p.waitForTimeout(1200)
  await auditar('inicio')

  // Recorre las vistas de estudiante por la navegación superior.
  for (const [nav, clave] of [['Mi expediente', 'expediente'], ['Mi foto', 'foto'], ['Mi carné', 'carne'], ['Citas', 'citas'], ['Carta egresado', 'carta']]) {
    await p.locator(`button.nav-link:has-text("${nav}")`).first().click()
    await p.waitForTimeout(800)
    await auditar(clave)
  }

  await ctx.close()
  return resultados
}
