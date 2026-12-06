/**
 * Tests unitarios de lib/utils.js (vitest).
 *
 * nuevaIdemKey genera la idempotency_key de las operaciones de emisión
 * (POST /carnes, POST /cartas-egresado): debe ser string no vacío y
 * distinto en cada llamada (UUID v4 o fallback timestamp+aleatorio).
 */
import { describe, expect, it } from 'vitest'
import { nuevaIdemKey } from './utils.js'

describe('nuevaIdemKey', () => {
  it('devuelve string no vacío', () => {
    expect(typeof nuevaIdemKey()).toBe('string')
    expect(nuevaIdemKey().length).toBeGreaterThan(8)
  })
  it('dos llamadas dan valores distintos', () => {
    expect(nuevaIdemKey()).not.toBe(nuevaIdemKey())
  })
})
