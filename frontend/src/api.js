/**
 * Cliente HTTP de la API REST del backend (FastAPI /api/v1).
 *
 * Todas las llamadas pasan por `request()`, que centraliza:
 * - Base URL configurable por VITE_API_BASE (default '/api/v1', mismo origen
 *   en producción tras el proxy de nginx; en dev Vite proxea /api).
 * - `credentials: 'include'` para que el navegador envíe las cookies
 *   HttpOnly de sesión (patrón BFF: el frontend nunca ve los tokens).
 * - JSON automático: serializa bodies a JSON (excepto FormData, que va
 *   crudo para multipart de fotos) y parsea respuestas JSON o texto.
 * - Errores normalizados: cualquier fallo de red o HTTP no-2xx lanza
 *   `ApiError` con el formato único del backend {error_code, mensaje, ...}.
 *
 * El objeto `api` agrupa los endpoints por integración (INT-09..INT-17),
 * manteniendo la correspondencia 1:1 con los routers del backend.
 */

/** URL base de la API: VITE_API_BASE o '/api/v1' (mismo origen tras nginx). */
const API_BASE = (import.meta.env.VITE_API_BASE || '/api/v1').replace(/\/$/, '')

/**
 * Error de API normalizado.
 *
 * Envuelve la respuesta de error del backend en un Error con:
 * - `status`: código HTTP (0 = fallo de red sin respuesta).
 * - `code`: error_code del catálogo (ERR_*).
 * - `detalle`: payload estructurado opcional (p. ej. errores de validación).
 * - `requestId`: correlación con los logs del servidor.
 */
export class ApiError extends Error {
  constructor(status, payload) {
    super(payload?.mensaje || payload?.error_code || `HTTP ${status}`)
    this.status = status
    this.code = payload?.error_code
    this.detalle = payload?.detalle
    this.requestId = payload?.request_id
  }
}

/**
 * Ejecuta una llamada fetch a la API con el manejo común.
 *
 * @param {string} path - ruta relativa a API_BASE (p. ej. '/sesion').
 * @param {object} [opts]
 * @param {string} [opts.method='GET'] - método HTTP.
 * @param {*} [opts.body] - body JSON o FormData (multipart).
 * @param {object} [opts.headers] - cabeceras extra.
 * @param {boolean} [opts.raw] - reservado (devuelve la respuesta tal cual).
 * @returns {Promise<*>} JSON parseado, texto o null en 204.
 * @throws {ApiError} ERR_SIN_CONEXION (red) o el error_code del backend.
 */
async function request(path, { method = 'GET', body, headers, raw, cache } = {}) {
  let res
  try {
    res = await fetch(`${API_BASE}${path}`, {
      method,
      ...(cache ? { cache } : {}),
      // Incluye cookies HttpOnly (sesión BFF) en todas las llamadas same-origin.
      credentials: 'include',
      // Content-Type JSON solo cuando el body NO es FormData (multipart pone
      // el suyo con el boundary); sin body no se manda la cabecera.
      headers: body && !(body instanceof FormData)
        ? { 'Content-Type': 'application/json', ...headers }
        : headers,
      body: body instanceof FormData ? body : body ? JSON.stringify(body) : undefined,
    })
  } catch {
    // Fallo de red (offline, DNS, CORS): se traduce a un ApiError reconocible
    // para que la UI muestre "Sin conexión" en vez de un error genérico.
    throw new ApiError(0, { error_code: 'ERR_SIN_CONEXION', mensaje: 'Sin conexión a la red' })
  }
  // 204 No Content (DELETE exitoso, etc.) no tiene cuerpo que parsear.
  if (res.status === 204) return null
  const ct = res.headers.get('content-type') || ''
  // Parsea según Content-Type: JSON para la API, texto plano como respaldo.
  const data = ct.includes('json') ? await res.json() : await res.text()
  if (!res.ok) throw new ApiError(res.status, typeof data === 'object' ? data : { mensaje: data })
  return raw ? data : data
}

/**
 * Construye el query string de una llamada GET.
 *
 * Omite parámetros null/undefined/vacíos y recorta strings (evita filtros
 * con espacios accidentales). Devuelve '?a=1&b=2' o '' si no hay nada.
 *
 * @param {object} [params] - pares clave/valor de la query.
 * @returns {string} query string con '?' inicial o vacío.
 */
const q = (params) => {
  const entries = Object.entries(params || {})
    .map(([k, v]) => [k, typeof v === 'string' ? v.trim() : v])
    .filter(([, v]) => v != null && v !== '')
  const s = new URLSearchParams(entries)
  return s.toString() ? `?${s}` : ''
}

/**
 * Fachada de la API: un método por endpoint del backend.
 *
 * Agrupado por integración para trazabilidad con la documentación:
 * INT-09 sesión · INT-10 titulares · INT-11 fotos · INT-12 carnés ·
 * INT-13 carta · INT-14 expediente · INT-16 citas · INT-15/17 admin.
 */
export const api = {
  /** Healthcheck ligero de la app (solo BD). */
  salud: () => request('/salud'),
  /** Identidad del nodo que respondió (para verificar el balanceo). */
  info: () => request('/info'),
  // INT-09 sesión (BFF: cookies HttpOnly, nunca tokens en el cliente)
  /** Inicia OIDC: FastAPI guarda state, nonce y PKCE en Redis. */
  iniciarLoginOidc: (forzarLogin = false) => request('/sesion/oidc/inicio', {
    method: 'POST',
    body: forzarLogin ? { forzar_login: true } : undefined,
  }),
  /** Canjea el callback OIDC o el identificador manual STUB por una sesión. */
  crearSesion: (code, state = '', codeVerifier = '') =>
    request('/sesion', { method: 'POST', body: { code, state, code_verifier: codeVerifier } }),
  /** Datos de la sesión vigente (sub, rol, titular_id, cuenta_activa). */
  sesionActual: () => request('/sesion/actual'),
  /** Compatibilidad con proveedores con refresh; desactivado para Campus. */
  renovarSesion: () => request('/sesion/renovar', { method: 'POST' }),
  /** Cierra la sesión local y devuelve la URL de logout del IdP. */
  cerrarSesion: (postLogoutRedirectUri) =>
    request('/sesion/cierre', {
      method: 'POST',
      body: postLogoutRedirectUri ? { post_logout_redirect_uri: postLogoutRedirectUri } : undefined,
    }),
  // INT-10 titulares
  /** Listado paginado de titulares (staff): ?q=&estado=&pagina=&tamano=. */
  titulares: (params) => request(`/titulares${q(params)}`),
  /** Detalle de un titular por id. */
  titular: (id) => request(`/titulares/${id}`),
  /** Alta de titular (staff): crea titular + cuenta en el IdP. */
  crearTitular: (body) => request('/titulares', { method: 'POST', body }),
  /** Edición parcial de un titular (staff o campos de contacto propios). */
  editarTitular: (id, body) => request(`/titulares/${id}`, { method: 'PATCH', body }),
  /** Pre-chequeo consolidado para Generar carné / Emitir carta. */
  elegibilidad: (id) => request(`/titulares/${id}/elegibilidad`),
  /** Actualiza datos académicos de un estudiante (staff). */
  editarDatosAcademicos: (id, body) => request(`/titulares/${id}/datos-academicos`, { method: 'PUT', body }),
  /** Baja lógica del titular + cuenta (staff). */
  inactivarTitular: (id) => request(`/titulares/${id}/inactivacion`, { method: 'POST' }),
  /** Catálogo oficial de adscripciones INT-07 (para formularios). */
  adscripciones: (params) => request(`/catalogos/adscripciones${q(params)}`),
  // INT-11 fotos
  /** Historial de fotos de un titular. */
  fotos: (tid) => request(`/titulares/${tid}/fotografias`),
  /** Sube una foto (multipart/form-data) para un titular. */
  subirFoto: (tid, file) => {
    const fd = new FormData()
    fd.append('file', file)
    return request(`/titulares/${tid}/fotografias`, { method: 'POST', body: fd })
  },
  /** URL del contenido binario de una foto (se usa en <img>/descargas). */
  fotoContenido: (fid) => fetch(`${API_BASE}/fotografias/${fid}/contenido`, { credentials: 'include' }),
  /** Reemplaza el contenido de una foto (nueva fila + delete de la vieja). */
  reemplazarFoto: (fid, file) => {
    const fd = new FormData()
    fd.append('file', file)
    return request(`/fotografias/${fid}`, { method: 'PUT', body: fd })
  },
  /** Confirma una foto presencialmente (staff, presente=true). */
  confirmarFoto: (fid, presente = true) => request(`/fotografias/${fid}/confirmacion`, { method: 'POST', body: { presente } }),
  /** Borra una foto no vinculada a carné (204 sin cuerpo). */
  eliminarFoto: (fid) => request(`/fotografias/${fid}`, { method: 'DELETE' }),
  /** Cola de fotos CARGADA pendientes de confirmación (staff). */
  fotosPendientes: () => request('/fotografias/pendientes'),
  // INT-12 carnés
  /** Emite o renueva un carné (idempotente por idempotency_key). */
  emitirCarne: (body) => request('/carnes', { method: 'POST', body }),
  /** Consulta un carné por código. */
  carne: (codigo) => request(`/carnes/${codigo}`),
  /** Datos para la vista de impresión del carné (staff). */
  carneImprimible: (codigo) => request(`/carnes/${codigo}/imprimible`),
  /** Carné EMITIDO vigente del titular. */
  carneDeTitular: (tid) => request(`/titulares/${tid}/carne`),
  /** Verificación pública del QR (sin auth): estado y vigencia. */
  verificarCarne: (codigo) => request(`/carnes/${codigo}/verificacion`),
  // INT-13 carta de egresado
  /** Emite una carta de egresado (staff, idempotente). */
  emitirCarta: (body) => request('/cartas-egresado', { method: 'POST', body }),
  /** Carta del titular (propia para usuario, cualquiera para staff). */
  cartaDeTitular: (tid) => request(`/titulares/${tid}/carta`),
  /** Consulta una carta por número. */
  carta: (numero) => request(`/cartas-egresado/${numero}`),
  /** URL del documento HTML imprimible de la carta. */
  cartaDocumento: (numero) => `${API_BASE}/cartas-egresado/${numero}/documento`,
  // INT-14 expediente
  /** Expediente del propio usuario (datos + campos editables). */
  miExpediente: () => request('/mi-expediente'),
  /** Actualiza los datos de contacto propios (RN-19). */
  miContacto: (body) => request('/mi-expediente/contacto', { method: 'PATCH', body }),
  /** Panel de solvencia propio (Colecturía + Biblioteca). */
  miSolvencia: () => request('/mi-solvencia'),
  // INT-16 citas
  /** Franjas de atención disponibles (?fecha=YYYY-MM-DD opcional). */
  franjas: (fecha) => request(`/citas/franjas${q({ fecha })}`),
  /** Reserva una cita en una franja. */
  crearCita: (franjaId) => request('/citas', { method: 'POST', body: { franja_id: franjaId } }),
  /** Citas del usuario (o todas para staff). */
  misCitas: () => request('/citas'),
  /** Cancela una cita CONFIRMADA y libera el cupo. */
  cancelarCita: (cid) => request(`/citas/${cid}`, { method: 'DELETE' }),
  // INT-15/17 admin
  /** Configuración efectiva del entorno (solo ADMINISTRADOR). */
  entorno: () => request('/entorno', { cache: 'no-store' }),
  /** Healthcheck de infraestructura (Redis + Postgres). */
  health: () => request('/health'),
  /** Bitácora de auditoría paginada/filtrable (solo ADMINISTRADOR). */
  bitacora: (params) => request(`/bitacora${q(params)}`),
}

export { API_BASE }
