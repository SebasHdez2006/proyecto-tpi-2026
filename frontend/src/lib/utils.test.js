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
