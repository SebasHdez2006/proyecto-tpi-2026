// e2e-vistas.func.js — Regresión E2E del rediseño UI/UX sobre TODAS las vistas.
//
// Qué hace: abre una página Playwright nueva (viewport 1280×900, service worker
// bloqueado para que no interfiera el PWA), intercepta **/api/v1/** con
// `page.route` y responde con un mock en memoria que simula la sesión y los
// datos de cada rol. Luego recorre la app como haría un usuario real:
//   1) login como USUARIO (estudiante ST24001): inicio, expediente, foto,
//      carné, citas (incluye reservar una franja), carta egresado.
//   2) login como ENCARGADO: titulares, gestionar foto (abre la revisión),
//      generar carné (búsqueda -> elegibilidad -> vista previa), emitir carta.
//   3) login como ADMINISTRADOR: entorno y bitácora (incluye cambiar filtro).
//
// Por qué mockear la API: la regresión de UI no debe depender de Postgres,
// Redis ni Keycloak — el objetivo es detectar roturas de renderizado,
// navegación y llamadas a endpoints que el frontend ya no espera.
//
// Qué devuelve: un objeto `resumen` con `vistas` (título de cada panel
// visitada), llaves de verificación puntuales (cita_reserva, revision_foto,
// generar_preview, carta_preview, bitacora_filtro) y `errores` (pageerror,
// respuestas 404 inesperadas y errores de consola). run.mjs lo evalúa y
// marca la suite en rojo si `errores` no está vacío.
//
// Compatible con dos runners: run.mjs (Playwright local) y browser_run_code
// del entorno MCP — por eso es una expresión `async (page) => {...}` que se
// evalúa tal cual, sin imports.
async (page) => {
  const errores = []
  const resumen = { vistas: {}, errores }

  // Contexto propio (no el `page` recibido): viewport fijo y SW bloqueado.
  // serviceWorkers:'block' evita que el PWA cachee respuestas entre corridas.
  const browser = page.context().browser()
  const ctx = await browser.newContext({ serviceWorkers: 'block', viewport: { width: 1280, height: 900 } })
  const p = await ctx.newPage()
  // Cualquier excepción JS no capturada por React se anota como error.
  p.on('pageerror', (e) => errores.push(`pageerror: ${e.message}`))
  // El 404 de /titulares/{id}/carta es el caso esperado «el titular aún no
  // tiene carta» (RN-18: se emite solo si cumple requisitos); cualquier otro
  // 404 indica una llamada a endpoint inexistente o typo en la URL.
  const sinCarta = (u) => /\/titulares\/\d+\/carta$/.test(u)
  p.on('response', (r) => { if (r.status() === 404 && !sinCarta(r.url())) errores.push(`404: ${r.url()}`) })
  // Errores de consola: se ignoran los que contienen "401" (el frontend los
  // usa para detectar sesión expirada, es ruido esperado) y los de la carta.
  p.on('console', (m) => { if (m.type() === 'error' && !m.text().includes('401') && !sinCarta(m.location()?.url || '')) errores.push(`console: ${m.text()}`) })

  // ---------- Estado mutable del mock ----------
  // `state` simula lo que el backend resolvería por sesión: rol del actor,
  // titular asociado y si hay sesión activa (login/logout del mock).
  const state = { rol: 'USUARIO', titular_id: 7, logueado: false }
  // Titular base = estudiante_test del seed (ST24001, INT-09).
  const TITULAR = {
    id: 7, identificador: 'ST24001', nombre_completo: 'María Fernanda López',
    tipo: 'ESTUDIANTE', estado: 'ACTIVO', facultad_codigo: 'FIA',
    escuela_codigo: 'IMI', carrera_codigo: 'IMB', tipo_carta: 'ORDINARIA',
    carta_referencia: '', telefono: '7777-1234', correo: 'maria@ues.edu.sv',
    direccion: 'San Salvador', fecha_nacimiento: '2003-04-12',
  }
  // Datos académicos que habilitan elegibilidad de carné/carta (EF-13).
  const DATOS_ACAD = { calidad: 'EGRESADO', cum: 8.4, carrera_finalizada: true, cuota_mensual: 25 }
  // Carné emitido vigente (RN-16/RN-22): datos_qr es el payload que Codex
  // Camera escanea en la verificación pública (INT-05).
  const CARNE = {
    id: 3, codigo: 'CAR-2026-000123', titular_id: 7, titular: TITULAR.nombre_completo,
    identificador: 'ST24001', fotografia_id: 11, tipo_tramite: 'EMISION',
    estado: 'EMITIDO', fecha_emision: '2026-01-15T10:00:00', fecha_vencimiento: '2027-01-15',
    monto_derecho: 15, datos_qr: { v: 1, c: 'CAR-2026-000123', f: '2027-01-15' },
  }
  // Franjas de atención (RN-15): mezcla de con cupo, agotada y de otro día
  // para ejercitar los estados is-agotada / disabled de la UI.
  const FRANJAS = [
    { id: 1, fecha: '2026-02-10', hora_inicio: '08:00', hora_fin: '09:00', cupo_max: 4, cupos_ocupados: 1, disponibles: 3 },
    { id: 2, fecha: '2026-02-10', hora_inicio: '09:00', hora_fin: '10:00', cupo_max: 4, cupos_ocupados: 4, disponibles: 0 },
    { id: 3, fecha: '2026-02-11', hora_inicio: '08:00', hora_fin: '09:00', cupo_max: 4, cupos_ocupados: 0, disponibles: 4 },
  ]
  const CITAS = [{ id: 9, titular_id: 7, franja_id: 3, estado: 'CONFIRMADA', comprobante: 'CITA-9F3K2', solicitada_en: '2026-02-01T12:00:00' }]
  const FOTOS = [
    { id: 11, titular_id: 7, formato: 'JPG', tamano_bytes: 120000, origen: 'SUBIDA', estado: 'CONFIRMADA', es_activa: true, cita_id: null, confirmada_en: '2026-01-10T15:00:00' },
  ]
  // Cola de revisión de fotos del personal (INT-11): una vinculada a carné y
  // una sin vincular, para cubrir ambos casos del panel de gestión.
  const PENDIENTES = [
    { id: 21, identificador: 'EG24069', titular: 'José Antonio Ruiz', creado_en: '2026-02-05T09:30:00', vinculada_a_carne: false, formato: 'PNG', tamano_bytes: 98 * 1024, origen: 'CITA', estado: 'CARGADA' },
    { id: 22, identificador: 'ST24002', titular: 'Ana Lucía Mena', creado_en: '2026-02-05T10:15:00', vinculada_a_carne: true, formato: 'JPG', tamano_bytes: 140 * 1024, origen: 'SUBIDA', estado: 'CARGADA' },
  ]
  // Catálogo de titulares para la vista staff (búsqueda por q).
  const TITULARES = [
    { ...TITULAR },
    { id: 8, identificador: 'EG24069', nombre_completo: 'José Antonio Ruiz', tipo: 'ESTUDIANTE', estado: 'ACTIVO', facultad_codigo: 'FCA' },
    { id: 9, identificador: 'DC11001', nombre_completo: 'Prof. Carlos Vega', tipo: 'DOCENTE', estado: 'INACTIVO', facultad_codigo: 'FIA' },
    { id: 10, identificador: 'EM22005', nombre_completo: 'Licda. Rosa Interiano', tipo: 'EMPLEADO', estado: 'ACTIVO', facultad_codigo: 'FCAH' },
  ]
  // Elegibilidad completa para el flujo staff (elegibilidad -> preview):
  // foto CONFIRMADA + carné vigente + solvente -> trámite RENOVACIÓN con
  // monto de derecho (RN-22).
  const ELEGIBILIDAD = {
    titular: TITULAR,
    datos_academicos: DATOS_ACAD,
    foto: { id: 11, estado: 'CONFIRMADA', es_activa: true, formato: 'JPG' },
    carne: { id: 3, codigo: 'CAR-2026-000123', estado: 'EMITIDO', tipo_tramite: 'EMISION', fecha_vencimiento: '2027-01-15' },
    carta: null,
    solvencia: { disponible: true, solvente: true, rubros: [] },
    multas: { disponible: true, solvente: true, multas: [] },
    derecho_carne: { tramite: 'RENOVACION', monto: 10 },
  }
  const CARTA = { numero: 'CARTA-2026-0042', titular_id: 7, calidad_al_emitir: 'EGRESADO', cum_al_emitir: 8.4, fecha_emision: '2026-02-01T09:00:00', estado: 'EMITIDA' }
  // PNG de 1x1 transparente: placeholder para /fotografias/{id}/contenido
  // (la UI solo necesita que la respuesta sea image/* con bytes válidos).
  const PNG_1PX = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==', 'base64')

  // Atajo para responder JSON con el status indicado.
  const json = (route, data, status = 200) =>
    route.fulfill({ status, contentType: 'application/json', body: JSON.stringify(data) })

  // ---------- Router del mock ----------
  // Replica el contrato de la API por método+ruta. Cualquier ruta no
  // contemplada devuelve 404 "Mock sin ruta" para que el test lo detecte
  // como error en vez de fallar silenciosamente.
  await p.route('**/api/v1/**', async (route) => {
    const url = new URL(route.request().url())
    const path = url.pathname.replace('/api/v1', '')
    const method = route.request().method()

    // Endpoints públicos / infraestructura.
    if (path === '/info') return json(route, { node_id: 'app1', app_entorno: 'DESARROLLO', environment: 'dev' })
    if (path === '/salud') return json(route, { estado: 'OK' })
    if (path === '/health') return json(route, { status: 'ok', checks: { redis: 'ok', database: 'ok' } })
    if (path === '/entorno') return json(route, { app_entorno: 'DESARROLLO', node_id: 'app1', auth: { modo: 'STUB' }, integraciones: { colecturia: 'STUB', biblioteca: 'STUB' } })
    // Bitácora: 60 filas sintéticas para ejercitar paginación/filtros del admin.
    if (path === '/bitacora') {
      const items = Array.from({ length: 60 }, (_, i) => ({
        id: 1000 - i, creado_en: `2026-02-0${(i % 5) + 1}T10:${String(i % 60).padStart(2, '0')}:00`,
        evento: ['SESION_CREADA', 'CARNE_EMITIDO', 'FOTO_CONFIRMADA', 'CITA_RESERVADA'][i % 4],
        resultado: 'OK', entidad: ['cuentas', 'carnes', 'fotografias', 'citas'][i % 4], entidad_id: i + 1,
        actor_cuenta_id: i % 3 ? 5 : null, actor_servicio_id: i % 3 ? null : 2, actor_sistema: i % 7 === 0 ? 'scheduler' : null,
        request_id: `req-${i.toString(16).padStart(8, '0')}`, detalle: i % 4 === 0 ? { campos: ['estado'] } : null,
        ip_origen: '10.0.0.5',
      }))
      return json(route, { items, total: 137 })
    }
    // Sesión: POST crea (guarda rol en state.logueado), GET actual exige
    // sesión, cierre la desactiva, renovar es no-op. Refleja INT-09/RN-01.
    if (path === '/sesion' && method === 'POST') {
      state.logueado = true
      return json(route, { rol: state.rol, expira_en: Math.floor(Date.now() / 1000) + 28800 }, 201)
    }
    if (path === '/sesion/actual') {
      if (!state.logueado) return json(route, { error_code: 'ERR_NO_AUTENTICADO', mensaje: 'Sin sesión' }, 401)
      return json(route, { sub: 'test', rol: state.rol, titular_id: state.titular_id, cuenta_activa: true })
    }
    if (path === '/sesion/cierre') { state.logueado = false; return json(route, { ok: true }) }
    if (path === '/sesion/renovar') return json(route, { ok: true })
    // Expediente propio (INT-14): GET trae datos_academicos + campos_editables;
    // PATCH contacto responde el titular actualizado.
    if (path === '/mi-expediente' && method === 'GET') {
      return json(route, { ...TITULAR, datos_academicos: DATOS_ACAD, campos_editables: ['telefono', 'correo', 'direccion'] })
    }
    if (path === '/mi-expediente/contacto' && method === 'PATCH') return json(route, { ...TITULAR })
    // Solvencia/multas (INT-03/INT-08): multas con adeudo para la alerta de Inicio.
    if (path === '/mi-solvencia') {
      return json(route, {
        solvencia: { disponible: true, solvente: true, rubros: [] },
        multas: { disponible: true, solvente: false, multas: [{ concepto: 'Material dañado', monto: 12.5 }] },
      })
    }
    // ---- documentos / fotos / citas del titular ----
    // Carné vigente del titular (GET /titulares/{id}/carne).
    const mTitCarne = path.match(/^\/titulares\/(\d+)\/carne$/)
    if (mTitCarne && method === 'GET') return json(route, CARNE)
    // Carta: solo personal la ve; al estudiante le da 404 (aún no emitida).
    const mTitCarta = path.match(/^\/titulares\/(\d+)\/carta$/)
    if (mTitCarta && method === 'GET') {
      return state.rol !== 'USUARIO' ? json(route, CARTA) : json(route, { error_code: 'ERR_NO_ENCONTRADO', mensaje: 'Sin carta' }, 404)
    }
    // Fotografías del titular: listado + subida (POST -> CARGADA, INT-11).
    const mTitFotos = path.match(/^\/titulares\/(\d+)\/fotografias$/)
    if (mTitFotos && method === 'GET') return json(route, { items: FOTOS })
    if (mTitFotos && method === 'POST') return json(route, { id: 30, estado: 'CARGADA' }, 201)
    // Cola de revisión del personal.
    if (path === '/fotografias/pendientes') return json(route, { items: PENDIENTES })
    // Binario de la foto: PNG 1x1 (la UI solo valida content-type y render).
    const mFotoCont = path.match(/^\/fotografias\/(\d+)\/contenido$/)
    if (mFotoCont) {
      return route.fulfill({ status: 200, contentType: 'image/png', body: PNG_1PX })
    }
    // Confirmación de foto (staff): marca presente -> CONFIRMADA.
    const mFotoConf = path.match(/^\/fotografias\/(\d+)\/confirmacion$/)
    if (mFotoConf && method === 'POST') return json(route, { ok: true })
    // Borrado de foto (DELETE): solo si no está vinculada a un carné.
    const mFotoDel = path.match(/^\/fotografias\/(\d+)$/)
    if (mFotoDel && method === 'DELETE') return route.fulfill({ status: 204, body: '' })
    // Citas (INT-16): listado propio, reserva (POST -> 201 con comprobante),
    // cancelación (DELETE -> CANCELADA) y franjas disponibles.
    if (path === '/citas' && method === 'GET') return json(route, { items: CITAS })
    if (path === '/citas' && method === 'POST') return json(route, { ...CITAS[0], id: 10, franja_id: 1, comprobante: 'CITA-NUEVA1' }, 201)
    const mCitaDel = path.match(/^\/citas\/(\d+)$/)
    if (mCitaDel && method === 'DELETE') return route.fulfill({ status: 204, body: '' })
    if (path === '/citas/franjas') return json(route, { items: FRANJAS })
    // ---- staff ----
    // Búsqueda de titulares (GET /titulares?q=) y alta (POST -> 201).
    if (path === '/titulares' && method === 'GET') {
      const q = (url.searchParams.get('q') || '').toLowerCase()
      const items = q ? TITULARES.filter((t) => t.identificador.toLowerCase().includes(q) || t.nombre_completo.toLowerCase().includes(q)) : TITULARES
      return json(route, { items, total: items.length })
    }
    if (path === '/titulares' && method === 'POST') return json(route, { id: 99, ...TITULAR, identificador: 'ST99999' }, 201)
    // Elegibilidad del titular (pre-chequeo para carné/carta, INT-10).
    const mEleg = path.match(/^\/titulares\/(\d+)\/elegibilidad$/)
    if (mEleg) return json(route, ELEGIBILIDAD)
    // Datos académicos editables por staff (PUT).
    const mAcad = path.match(/^\/titulares\/(\d+)\/datos-academicos$/)
    if (mAcad && method === 'PUT') return json(route, { titular_id: 7, ...DATOS_ACAD })
    // Inactivación del titular (POST -> RN-11).
    const mInact = path.match(/^\/titulares\/(\d+)\/inactivacion$/)
    if (mInact && method === 'POST') return json(route, { ok: true })
    // PATCH parcial del titular (datos personales por staff).
    const mTitPatch = path.match(/^\/titulares\/(\d+)$/)
    if (mTitPatch && method === 'PATCH') return json(route, { ...TITULAR, ...JSON.parse(route.request().postData() || '{}') })
    // Catálogos de adscripción (facultad/escuela/carrera, INT-10).
    if (path === '/catalogos/adscripciones') return json(route, { items: [] })
    // Emisión/renovación de carné (POST -> 201 con nuevo código).
    if (path === '/carnes' && method === 'POST') return json(route, { ...CARNE, codigo: 'CAR-2026-000124', estado: 'EMITIDO' }, 201)
    // Emisión de carta de egresado (POST -> 201 con nuevo número).
    if (path === '/cartas-egresado' && method === 'POST') return json(route, { ...CARTA, numero: 'CARTA-2026-0043' }, 201)
    // Documento HTML imprimible de la carta (GET /documento -> text/html).
    const mCartaDoc = path.match(/^\/cartas-egresado\/([^/]+)\/documento$/)
    if (mCartaDoc) return route.fulfill({ status: 200, contentType: 'text/html', body: '<h1>Carta</h1>' })
    // Fallback: ruta no contemplada -> 404 para que `errores` la capture.
    return json(route, { error_code: 'ERR_NO_ENCONTRADO', mensaje: `Mock sin ruta: ${method} ${path}` }, 404)
  })

  // Visita una vista por su etiqueta de navegación y guarda el título del
  // panel resultante en resumen.vistas[clave] (sirve para detectar que la
  // vista montó el componente correcto y no quedó en blanco).
  const visitar = async (clave, nombre) => {
    await p.locator(`button.nav-link:has-text("${nombre}")`).first().click()
    await p.waitForTimeout(800)
    const titulo = await p.locator('.panel-title, .h3').first().textContent().catch(() => '')
    resumen.vistas[clave] = (titulo || '').trim().slice(0, 60)
  }
  // Simula el flujo de login: escribe el code en #login-code, pulsa
  // "Continuar" (POST /sesion del mock) y espera la appbar del shell.
  // `code` es el identificador que el mock asocia al rol/titular.
  const login = async (code, rol, titular_id) => {
    state.rol = rol; state.titular_id = titular_id
    await p.waitForSelector('#login-code', { timeout: 10000 })
    await p.fill('#login-code', code)
    await p.click('button:has-text("Continuar")')
    await p.waitForSelector('.appbar', { timeout: 10000 })
    await p.waitForTimeout(1000)
  }

  // ============ USUARIO (estudiante) ============
  // Login con el code del estudiante semilla; recorre sus 5 vistas.
  await p.goto('http://localhost:4173/', { waitUntil: 'domcontentloaded' })
  await login('ST24001', 'USUARIO', 7)
  resumen.vistas.inicio = 'appbar OK'

  // Las 5 vistas del rol USUARIO (plan §4: dashboard, expediente, foto, carné, citas, carta).
  await visitar('expediente', 'Mi expediente')
  await visitar('foto', 'Mi foto')
  await visitar('carne', 'Mi carné')
  await visitar('citas', 'Citas')
  await visitar('carta', 'Carta egresado')

  // La carta puede renderizar .empty-state (sin carta emitida -> 404 esperado)
  // o .carta-hoja (con carta). Ambas son válidas; se registra cuál salió.
  const cartaRender = await p.locator('.empty-state, .carta-hoja').count()
  resumen.vistas.carta_render = cartaRender > 0 ? 'renderiza' : 'VACÍO'

  // Citas: reservar una franja con cupo disponible y verificar que aparece
  // el resumen de confirmación (.cita-resumen con el comprobante).
  await p.locator('button.nav-link:has-text("Citas")').first().click()
  await p.waitForTimeout(600)
  const btnReservar = p.locator('.franja-item:not(.is-agotada) button:has-text("Reservar")').first()
  if (await btnReservar.count()) {
    await btnReservar.click()
    await p.waitForTimeout(700)
    resumen.cita_reserva = await p.locator('.cita-resumen').count() ? 'confirmada' : 'sin resumen'
  } else resumen.cita_reserva = 'sin franjas'

  // ============ ENCARGADO (staff) ============
  // Cierra sesión de estudiante y entra como encargado_test.
  await p.click('button:has-text("Salir")')
  await login('encargado_test', 'ENCARGADO', null)

  // Vistas operativas del encargado.
  await visitar('titulares', 'Titulares')
  await visitar('fotos-staff', 'Gestionar foto')
  await visitar('generar', 'Generar carné')
  await visitar('carta-staff', 'Emitir carta')

  // GestionarFotos: abrir el modo revisión sobre la primera foto pendiente
  // (debe montar .foto-review; Escape lo cierra).
  await p.locator('button.nav-link:has-text("Gestionar foto")').first().click()
  await p.waitForTimeout(800)
  const btnRevisar = p.locator('button:has-text("Revisar")').first()
  if (await btnRevisar.count()) {
    await btnRevisar.click()
    await p.waitForTimeout(600)
    resumen.revision_foto = await p.locator('.foto-review').count() ? 'abre' : 'NO abre'
    await p.keyboard.press('Escape')
    await p.waitForTimeout(300)
  } else resumen.revision_foto = 'sin botón Revisar'

  // GenerarCarne: buscar ST24001 -> elegir del listado -> la vista previa
  // del carné debe aparecer (.carnet-card/.carnet-scene) porque el mock
  // devuelve elegibilidad completa.
  await p.locator('button.nav-link:has-text("Generar carné")').first().click()
  await p.waitForTimeout(500)
  await p.fill('#selector-titular-busqueda', 'ST24001')
  await p.click('button[type="submit"]:has-text("Buscar")')
  await p.waitForTimeout(800)
  const btnElegir = p.locator('.list-group-item button').first()
  if (await btnElegir.count()) {
    await btnElegir.click()
    await p.waitForTimeout(900)
    resumen.generar_preview = await p.locator('.carnet-card, .carnet-scene, [class*="carnet"]').count() ? 'preview visible' : 'sin preview'
  } else resumen.generar_preview = 'sin resultados de búsqueda'

  // EmitirCarta: mismo flujo de selección; el preview es .carta-hoja.
  await p.locator('button.nav-link:has-text("Emitir carta")').first().click()
  await p.waitForTimeout(500)
  await p.fill('#selector-titular-busqueda', 'ST24001')
  await p.click('button[type="submit"]:has-text("Buscar")')
  await p.waitForTimeout(800)
  const btnElegir2 = p.locator('.list-group-item button').first()
  if (await btnElegir2.count()) {
    await btnElegir2.click()
    await p.waitForTimeout(900)
    resumen.carta_preview = await p.locator('.carta-hoja').count() ? 'preview visible' : 'sin preview'
  } else resumen.carta_preview = 'sin resultados'

  // ============ ADMIN ============
  // Cierra sesión de encargado y entra como admin_test.
  await p.click('button:has-text("Salir")')
  await login('admin_test', 'ADMINISTRADOR', null)

  // Vistas administrativas: Entorno (nodo, modo auth, integraciones) y Bitácora.
  await visitar('entorno', 'Entorno')
  await visitar('bitacora', 'Bitácora')

  // Bitácora: filtrar por evento CARNE_EMITIDO debe dejar filas visibles
  // (.bitacora-row). El mock devuelve 60 eventos variados; el filtro es
  // client-side sobre el listado recibido.
  await p.locator('#filtro-evento-bitacora').selectOption('CARNE_EMITIDO')
  await p.waitForTimeout(800)
  resumen.bitacora_filtro = await p.locator('tr.bitacora-row').count() ? 'filtra' : 'sin filas'

  await ctx.close()
  return resumen
}
