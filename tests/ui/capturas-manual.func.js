// capturas-manual.func.js — Genera las capturas de pantalla del manual de
// usuario (docs/manuales/usuario.md y docs/img/*.png) sobre el build de
// producción del frontend.
//
// Flujo: igual que e2e-vistas, intercepta **/api/v1/** con un mock en
// memoria (sesión simulada, datos de estudiante y de staff) y recorre la
// app capturando cada vista clave: login, inicio, carné, citas, móvil
// (inicio + panel "Más") y el flujo staff "Generar carné" con preview.
//
// Requisitos: cd frontend && npm run build && npm run preview
// (vite preview en localhost:4173 — es lo que run.mjs también levanta).
//
// 01-login.png muestra el botón OIDC real: para regenerarla hay que buildear
// con las vars VITE_IDP_* de deploy/.env. Con build STUB (por defecto) esa
// captura NO se sobrescribe, porque el formulario #login-code es solo dev.
// FOTO_B64 = retrato de prueba (tests/ui/fixtures/foto-perfil.jpg en base64).
//
// Solo corre con `run.mjs --todas` (o pidiéndola por nombre): reescribe
// archivos versionados en docs/img/, por eso queda fuera de la regresión
// por defecto (POR_DEFECTO en run.mjs).
async (page) => {
  // Foto de perfil embebida en base64 JPEG (tests/ui/fixtures/foto-perfil.jpg):
  // el mock la sirve como contenido de /fotografias/{id}/contenido para que
  // el carné y el expediente muestren una imagen real en las capturas.
  const FOTO_B64 =
    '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'
  // Decodifica el retrato base64 una sola vez; se reutiliza en cada
  // petición de /fotografias/{id}/contenido del mock.
  const FOTO = Buffer.from(FOTO_B64, 'base64')

  // Contexto propio a 1280×900 (viewport de escritorio para las capturas
  // de manual); el bloque móvil ajusta el viewport a 390×844 más abajo.
  const browser = page.context().browser()
  const ctx = await browser.newContext({ serviceWorkers: 'block', viewport: { width: 1280, height: 900 } })
  const p = await ctx.newPage()
  // Estado de sesión del mock (mismo patrón que e2e-vistas.func.js).
  const state = { rol: 'USUARIO', titular_id: 7, logueado: false }
  const TITULAR = { id: 7, identificador: 'ST24001', nombre_completo: 'María Fernanda López', tipo: 'ESTUDIANTE', estado: 'ACTIVO', facultad_codigo: 'FIA', escuela_codigo: 'IMI', carrera_codigo: 'IMB', telefono: '7777-1234', correo: 'maria@ues.edu.sv' }
  const DATOS = { calidad: 'EGRESADO', cum: 8.4, carrera_finalizada: true, cuota_mensual: 25 }
  const CARNE = { id: 3, codigo: 'CAR-2026-000123', titular_id: 7, titular: TITULAR.nombre_completo, identificador: 'ST24001', fotografia_id: 11, tipo_tramite: 'EMISION', estado: 'EMITIDO', fecha_emision: '2026-01-15T10:00:00', fecha_vencimiento: '2027-01-15', monto_derecho: 15, datos_qr: { v: 1, c: 'CAR-2026-000123', f: '2027-01-15' } }
  const FRANJAS = [
    { id: 1, fecha: '2026-12-08', hora_inicio: '08:00', hora_fin: '09:00', cupo_max: 4, cupos_ocupados: 1, disponibles: 3 },
    { id: 2, fecha: '2026-12-08', hora_inicio: '09:00', hora_fin: '10:00', cupo_max: 4, cupos_ocupados: 4, disponibles: 0 },
    { id: 5, fecha: '2026-12-08', hora_inicio: '10:00', hora_fin: '11:00', cupo_max: 4, cupos_ocupados: 2, disponibles: 2 },
    { id: 6, fecha: '2026-12-08', hora_inicio: '11:00', hora_fin: '12:00', cupo_max: 4, cupos_ocupados: 0, disponibles: 4 },
    { id: 3, fecha: '2026-12-09', hora_inicio: '08:00', hora_fin: '09:00', cupo_max: 4, cupos_ocupados: 0, disponibles: 4 },
    { id: 4, fecha: '2026-12-09', hora_inicio: '10:00', hora_fin: '11:00', cupo_max: 4, cupos_ocupados: 2, disponibles: 2 },
  ]
  const CITAS = [{ id: 9, titular_id: 7, franja_id: 3, estado: 'CONFIRMADA', comprobante: 'CITA-9F3K2', solicitada_en: '2026-12-01T12:00:00' }]
  const FOTOS = [{ id: 11, titular_id: 7, formato: 'JPG', tamano_bytes: 120000, origen: 'SUBIDA', estado: 'CONFIRMADA', es_activa: true }]
  // Elegibilidad para staff: titular elegible (solvente, foto confirmada,
  // carné vigente -> trámite RENOVACIÓN) → la vista previa queda habilitada.
  const ELEGIBILIDAD = {
    titular: TITULAR,
    datos_academicos: DATOS,
    foto: { id: 11, estado: 'CONFIRMADA', es_activa: true, formato: 'JPG' },
    carne: { id: 3, codigo: 'CAR-2026-000123', estado: 'EMITIDO', tipo_tramite: 'EMISION', fecha_vencimiento: '2027-01-15' },
    carta: null,
    solvencia: { disponible: true, solvente: true, rubros: [] },
    multas: { disponible: true, solvente: true, multas: [] },
    derecho_carne: { tramite: 'RENOVACION', monto: 10 },
  }
  const json = (r, d, s = 200) => r.fulfill({ status: s, contentType: 'application/json', body: JSON.stringify(d) })
  await p.route('**/api/v1/**', (route) => {
    const path = new URL(route.request().url()).pathname.replace('/api/v1', '')
    const m = route.request().method()
    if (path === '/info') return json(route, { node_id: 'app2', app_entorno: 'PRUEBAS' })
    if (path === '/sesion' && m === 'POST') { state.logueado = true; return json(route, { rol: state.rol, expira_en: 1 }, 201) }
    if (path === '/sesion/actual') return state.logueado ? json(route, { sub: 't', rol: state.rol, titular_id: state.titular_id, cuenta_activa: true }) : json(route, { error_code: 'X', mensaje: 'x' }, 401)
    if (path === '/sesion/cierre') { state.logueado = false; return json(route, { ok: true }) }
    if (path === '/mi-expediente') return json(route, { ...TITULAR, datos_academicos: DATOS, campos_editables: ['telefono', 'correo', 'direccion'] })
    if (path === '/mi-expediente/contacto') return json(route, { ...TITULAR })
    // Multas con adeudo: en Inicio se ve la alerta de solvencia que describe el manual.
    if (path === '/mi-solvencia') return json(route, { solvencia: { disponible: true, solvente: true, rubros: [] }, multas: { disponible: true, solvente: false, multas: [{ concepto: 'Material dañado', monto: 12.5 }] } })
    if (path.match(/^\/titulares\/\d+\/elegibilidad$/)) return json(route, ELEGIBILIDAD)
    if (path.match(/^\/titulares\/\d+\/carne$/)) return json(route, CARNE)
    if (path.match(/^\/titulares\/\d+\/carta$/)) return json(route, { error_code: 'X', mensaje: 'x' }, 404)
    if (path.match(/^\/titulares\/\d+\/fotografias$/)) return json(route, { items: FOTOS })
    if (path === '/citas') return json(route, { items: CITAS })
    if (path === '/citas/franjas') return json(route, { items: FRANJAS })
    if (path.match(/^\/fotografias\/\d+\/contenido$/)) return route.fulfill({ status: 200, contentType: 'image/jpeg', body: FOTO })
    if (path === '/titulares') return json(route, { items: [TITULAR], total: 1 })
    if (path === '/catalogos/adscripciones') return json(route, { items: [] })
    if (path === '/fotografias/pendientes') return json(route, { items: [] })
    if (path === '/salud') return json(route, { estado: 'OK' })
    if (path === '/health') return json(route, { status: 'ok', checks: { redis: 'ok', database: 'ok' } })
    if (path === '/entorno') return json(route, { app_entorno: 'PRUEBAS', node_id: 'app2', auth: { modo: 'STUB' }, integraciones: {} })
    if (path === '/bitacora') return json(route, { items: [], total: 0 })
    return json(route, { items: [], total: 0 })
  })

  const imgsListas = () => p.waitForFunction(
    () => [...document.images].every((i) => i.complete && i.naturalWidth > 0),
    null, { timeout: 8000 },
  ).catch(() => {})

  // La app fija min-height:100vh (body + .min-vh-100) y flex-grow estira <main>:
  // en vistas cortas quedan ~300px vacíos bajo el contenido. Para las capturas
  // se anula solo en la página (no toca la app real) y el documento queda a la
  // altura exacta del contenido. Hay que repetirlo tras cada navegación.
  const compactar = () => p.addStyleTag({
    content: 'html,body,.min-vh-100{min-height:0!important}',
  })
  // documentElement.scrollHeight nunca baja del alto del viewport, así que
  // además hay que ajustar el viewport a la altura real del contenido antes de
  // cada captura de escritorio (el alto cambia al navegar entre vistas).
  const ajustarAltura = async () => {
    const h = await p.evaluate(() =>
      Math.ceil(document.querySelector('.min-vh-100')?.getBoundingClientRect().height || 0))
    if (h > 0) {
      await p.setViewportSize({ width: 1280, height: h })
      await p.waitForTimeout(250)
    }
  }

  // Login (build con OIDC muestra "Iniciar sesión con tu cuenta institucional";
  // un build STUB muestra el formulario #login-code — .login-card cubre ambos)
  await p.goto('http://localhost:4173/', { waitUntil: 'domcontentloaded' })
  await p.waitForSelector('.login-card', { timeout: 15000 })
  await p.waitForTimeout(500)
  if (await p.locator('#login-code').count()) {
    console.log('01-login: build STUB detectado — se conserva la captura OIDC existente')
  } else {
    await p.screenshot({ path: 'docs/img/01-login.png' })
  }

  // Sesión: se simula el retorno del IdP recargando con el mock ya autenticado.
  state.logueado = true
  await p.reload({ waitUntil: 'domcontentloaded' })
  await p.waitForSelector('.appbar', { timeout: 15000 })
  await compactar()
  await p.waitForSelector('.carnet-scene', { timeout: 10000 }).catch(() => {})
  await imgsListas()
  await p.waitForTimeout(600)
  await ajustarAltura()
  await p.screenshot({ path: 'docs/img/02-inicio.png', fullPage: true })

  // Carné
  await p.locator('button.nav-link:has-text("Mi carné")').first().click()
  await p.waitForSelector('.carnet-scene', { timeout: 10000 })
  await imgsListas()
  await p.waitForTimeout(500)
  await ajustarAltura()
  await p.screenshot({ path: 'docs/img/03-carnet.png', fullPage: true })

  // Citas
  await p.locator('button.nav-link:has-text("Citas")').first().click()
  await p.waitForSelector('.cita-card', { timeout: 10000 })
  await p.waitForSelector('.franja-item', { timeout: 10000 })
  await p.waitForTimeout(400)
  await ajustarAltura()
  await p.screenshot({ path: 'docs/img/04-citas.png', fullPage: true })

  // Móvil: inicio + barra inferior + panel Más (viewport de teléfono)
  await p.setViewportSize({ width: 390, height: 844 })
  await p.locator('.bottomnav-item:has-text("Inicio")').click()
  await p.waitForSelector('.summary-panel', { timeout: 10000 })
  await imgsListas()
  await p.waitForTimeout(500)
  await p.screenshot({ path: 'docs/img/05-movil-inicio.png' })
  await p.locator('.bottomnav-item:has-text("Más")').click()
  await p.waitForSelector('.mas-sheet', { timeout: 5000 })
  await p.waitForTimeout(400)
  await p.screenshot({ path: 'docs/img/06-movil-mas.png' })
  await p.keyboard.press('Escape')

  // Staff: generar carné con vista previa (elegibilidad mockeada)
  await p.setViewportSize({ width: 1280, height: 900 })
  state.rol = 'ENCARGADO'; state.titular_id = null
  await p.goto('http://localhost:4173/', { waitUntil: 'domcontentloaded' })
  await p.waitForSelector('.appbar', { timeout: 15000 })
  await compactar()
  await p.locator('button.nav-link:has-text("Generar carné")').first().click()
  await p.waitForTimeout(500)
  await p.fill('#selector-titular-busqueda', 'ST24001')
  await p.click('button[type="submit"]:has-text("Buscar")')
  await p.waitForSelector('.list-group-item button', { timeout: 10000 })
  await p.locator('.list-group-item button').first().click()
  await p.waitForSelector('.carnet-scene', { timeout: 10000 })
  await imgsListas()
  await p.waitForTimeout(600)
  await ajustarAltura()
  await p.screenshot({ path: 'docs/img/07-generar-carne.png', fullPage: true })

  await ctx.close()
  return 'capturas OK'
}
