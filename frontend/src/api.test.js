/**
 * Tests unitarios de api.js (vitest).
 *
 * fetch se mockea con vi.stubGlobal — no hay red real. Cubre:
 * - GET exitoso devuelve el JSON parseado.
 * - Error HTTP → ApiError con status, error_code y mensaje del backend.
 * - Fallo de red (TypeError de fetch) → ApiError status 0 ERR_SIN_CONEXION.
 * - 204 No Content → null.
 * - Query string: omite params vacíos y codifica valores.
 * - POST: serializa body JSON y envía credentials:'include' (cookie BFF).
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { api, ApiError } from './api.js'

/** Instala un mock de fetch global y devuelve la vi.fn para inspección. */
function mockFetch(impl) {
  const fn = vi.fn(impl)
  vi.stubGlobal('fetch', fn)
  return fn
}

/** Construye un Response JSON con el status dado. */
const jsonRes = (status, body) => new Response(JSON.stringify(body), {
  status,
  headers: { 'content-type': 'application/json' },
})

afterEach(() => vi.unstubAllGlobals())

describe('api.request', () => {
  it('GET exitoso devuelve el JSON', async () => {
    mockFetch(async () => jsonRes(200, { ok: true }))
    await expect(api.salud()).resolves.toEqual({ ok: true })
  })

  it('error HTTP lanza ApiError con status y error_code', async () => {
    mockFetch(async () => jsonRes(404, { error_code: 'ERR_RECURSO_NO_ENCONTRADO', mensaje: 'no' }))
    const err = await api.titular(999).catch((e) => e)
    expect(err).toBeInstanceOf(ApiError)
    expect(err.status).toBe(404)
    expect(err.code).toBe('ERR_RECURSO_NO_ENCONTRADO')
  })

  it('fallo de red → ApiError status 0 ERR_SIN_CONEXION', async () => {
    mockFetch(async () => { throw new TypeError('fetch failed') })
    const err = await api.info().catch((e) => e)
    expect(err.status).toBe(0)
    expect(err.code).toBe('ERR_SIN_CONEXION')
  })

  it('204 → null', async () => {
    mockFetch(async () => new Response(null, { status: 204 }))
    await expect(api.cancelarCita(5)).resolves.toBeNull()
  })

  it('query string: filtra vacíos y codifica', async () => {
    const fn = mockFetch(async () => jsonRes(200, { items: [] }))
    await api.titulares({ tipo: 'ESTUDIANTE', q: '  ', estado: 'ACTIVO' })
    const url = fn.mock.calls[0][0]
    expect(url).toContain('/titulares?')
    expect(url).toContain('tipo=ESTUDIANTE')
    expect(url).toContain('estado=ACTIVO')
    // q='  ' (solo espacios) se trata como vacío y no va en la URL.
    expect(url).not.toContain('q=')
  })

  it('POST serializa body JSON y credentials include', async () => {
    const fn = mockFetch(async () => jsonRes(201, { id: 1 }))
    await api.crearCita(12)
    const [url, opts] = fn.mock.calls[0]
    expect(url).toContain('/citas')
    expect(opts.method).toBe('POST')
    expect(opts.credentials).toBe('include')
    expect(JSON.parse(opts.body)).toEqual({ franja_id: 12 })
  })

  it('reintento OIDC solicita al IdP mostrar otro usuario', async () => {
    const fn = mockFetch(async () => jsonRes(200, { authorization_url: 'https://idp.test/authorize' }))
    await api.iniciarLoginOidc(true)
    const [url, opts] = fn.mock.calls[0]
    expect(url).toContain('/sesion/oidc/inicio')
    expect(JSON.parse(opts.body)).toEqual({ forzar_login: true })
  })
})
