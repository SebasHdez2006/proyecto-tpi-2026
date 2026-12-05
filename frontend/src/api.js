const API_BASE = (import.meta.env.VITE_API_BASE || '/api/v1').replace(/\/$/, '')

export class ApiError extends Error {
  constructor(status, payload) {
    super(payload?.mensaje || payload?.error_code || `HTTP ${status}`)
    this.status = status
    this.code = payload?.error_code
    this.detalle = payload?.detalle
    this.requestId = payload?.request_id
  }
}

async function request(path, { method = 'GET', body, headers, raw } = {}) {
  let res
  try {
    res = await fetch(`${API_BASE}${path}`, {
      method,
      credentials: 'include',
      headers: body && !(body instanceof FormData)
        ? { 'Content-Type': 'application/json', ...headers }
        : headers,
      body: body instanceof FormData ? body : body ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new ApiError(0, { error_code: 'ERR_SIN_CONEXION', mensaje: 'Sin conexión a la red' })
  }
  if (res.status === 204) return null
  const ct = res.headers.get('content-type') || ''
  const data = ct.includes('json') ? await res.json() : await res.text()
  if (!res.ok) throw new ApiError(res.status, typeof data === 'object' ? data : { mensaje: data })
  return raw ? data : data
}

const q = (params) => {
  const entries = Object.entries(params)
    .map(([k, v]) => [k, typeof v === 'string' ? v.trim() : v])
    .filter(([, v]) => v != null && v !== '')
  const s = new URLSearchParams(entries)
  return s.toString() ? `?${s}` : ''
}

export const api = {
  salud: () => request('/salud'),
  info: () => request('/info'),
  // INT-09 sesión
  crearSesion: (code, codeVerifier, redirectUri) =>
    request('/sesion', { method: 'POST', body: { code, code_verifier: codeVerifier, redirect_uri: redirectUri } }),
  sesionActual: () => request('/sesion/actual'),
  renovarSesion: () => request('/sesion/renovar', { method: 'POST' }),
  cerrarSesion: (postLogoutRedirectUri) =>
    request('/sesion/cierre', {
      method: 'POST',
      body: postLogoutRedirectUri ? { post_logout_redirect_uri: postLogoutRedirectUri } : undefined,
    }),
  // INT-10 titulares
  titulares: (params) => request(`/titulares${q(params)}`),
  titular: (id) => request(`/titulares/${id}`),
  crearTitular: (body) => request('/titulares', { method: 'POST', body }),
  editarTitular: (id, body) => request(`/titulares/${id}`, { method: 'PATCH', body }),
  elegibilidad: (id) => request(`/titulares/${id}/elegibilidad`),
  editarDatosAcademicos: (id, body) => request(`/titulares/${id}/datos-academicos`, { method: 'PUT', body }),
  inactivarTitular: (id) => request(`/titulares/${id}/inactivacion`, { method: 'POST' }),
  adscripciones: () => request('/catalogos/adscripciones'),
  // INT-11 fotos
  fotos: (tid) => request(`/titulares/${tid}/fotografias`),
  subirFoto: (tid, file) => {
    const fd = new FormData()
    fd.append('file', file)
    return request(`/titulares/${tid}/fotografias`, { method: 'POST', body: fd })
  },
  fotoContenido: (fid) => fetch(`${API_BASE}/fotografias/${fid}/contenido`, { credentials: 'include' }),
  reemplazarFoto: (fid, file) => {
    const fd = new FormData()
    fd.append('file', file)
    return request(`/fotografias/${fid}`, { method: 'PUT', body: fd })
  },
  confirmarFoto: (fid, presente = true) => request(`/fotografias/${fid}/confirmacion`, { method: 'POST', body: { presente } }),
  eliminarFoto: (fid) => request(`/fotografias/${fid}`, { method: 'DELETE' }),
  fotosPendientes: () => request('/fotografias/pendientes'),
  // INT-12 carnés
  emitirCarne: (body) => request('/carnes', { method: 'POST', body }),
  carne: (codigo) => request(`/carnes/${codigo}`),
  carneImprimible: (codigo) => request(`/carnes/${codigo}/imprimible`),
  carneDeTitular: (tid) => request(`/titulares/${tid}/carne`),
  verificarCarne: (codigo) => request(`/carnes/${codigo}/verificacion`),
  // INT-13 carta de egresado
  emitirCarta: (body) => request('/cartas-egresado', { method: 'POST', body }),
  cartaDeTitular: (tid) => request(`/titulares/${tid}/carta`),
  carta: (numero) => request(`/cartas-egresado/${numero}`),
  cartaDocumento: (numero) => `${API_BASE}/cartas-egresado/${numero}/documento`,
  // INT-14 expediente
  miExpediente: () => request('/mi-expediente'),
  miContacto: (body) => request('/mi-expediente/contacto', { method: 'PATCH', body }),
  miSolvencia: () => request('/mi-solvencia'),
  // INT-16 citas
  franjas: (fecha) => request(`/citas/franjas${q({ fecha })}`),
  crearCita: (franjaId) => request('/citas', { method: 'POST', body: { franja_id: franjaId } }),
  misCitas: () => request('/citas'),
  cancelarCita: (cid) => request(`/citas/${cid}`, { method: 'DELETE' }),
  // INT-15/17 admin
  entorno: () => request('/entorno'),
  salud: () => request('/salud'),
  health: () => request('/health'),
  bitacora: (params) => request(`/bitacora${q(params)}`),
}

export { API_BASE }
