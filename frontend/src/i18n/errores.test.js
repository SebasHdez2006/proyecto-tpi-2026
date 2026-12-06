/**
 * Tests unitarios de i18n/errores.js (vitest).
 *
 * Verifica la prioridad de mensajeError: catálogo por error_code →
 * mensaje del backend → genérico por status → último recurso con ref.
 * Y que esErrorSesion detecta sesión vencida (401 o códigos de sesión).
 */
import { describe, expect, it } from 'vitest'
import { mensajeError, esErrorSesion } from './errores.js'

describe('mensajeError', () => {
  it('error conocido del catálogo → mensaje de interfaz', () => {
    expect(mensajeError({ code: 'ERR_SIN_CUPO' })).toContain('horario se acaba de llenar')
    expect(mensajeError({ code: 'ERR_NO_AUTENTICADO' })).toContain('sesión')
  })
  it('401 sin código conocido también es sesión vencida', () => {
    expect(mensajeError({ status: 401 })).toContain('sesión')
  })
  it('404 genérico', () => {
    expect(mensajeError({ status: 404 })).toContain('No se encontró')
  })
  it('código desconocido con mensaje del backend → mensaje + ref', () => {
    const msg = mensajeError({ code: 'ERR_NUEVO', message: 'Fallo raro', requestId: 'abcdef123456' })
    expect(msg).toContain('Fallo raro')
    expect(msg).toContain('abcdef12')
  })
  it('sin error → genérico', () => {
    expect(mensajeError(null)).toContain('inesperado')
  })
})

describe('esErrorSesion', () => {
  it('401 o códigos de sesión → true', () => {
    expect(esErrorSesion({ status: 401 })).toBe(true)
    expect(esErrorSesion({ code: 'ERR_TOKEN_REVOCADO' })).toBe(true)
    expect(esErrorSesion({ status: 403 })).toBe(false)
    expect(esErrorSesion(null)).toBe(false)
  })
})
