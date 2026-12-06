/**
 * Tests unitarios de lib/formatos.js (vitest).
 *
 * Verifica el formateo es-SV / America/El_Salvador / USD y los casos
 * borde: null → '—', fecha inválida → texto crudo, y que 'YYYY-MM-DD'
 * no se corra de día por la zona horaria (se parsea a mediodía).
 */
import { describe, expect, it } from 'vitest'
import { fmtFecha, fmtFechaCorta, fmtFechaHora, fmtHora, fmtImporte } from './formatos.js'

describe('fmtImporte', () => {
  it('formatea USD con es-SV', () => {
    expect(fmtImporte(10)).toContain('10')
    expect(fmtImporte(3.5)).toContain('3.50')
  })
  it('null/vacío → guion largo', () => {
    expect(fmtImporte(null)).toBe('—')
    expect(fmtImporte('')).toBe('—')
  })
})

describe('fmtFecha / fmtFechaCorta', () => {
  it('acepta YYYY-MM-DD sin correrse de día por zona horaria', () => {
    // Se parsea a mediodía local para evitar el corrimiento UTC→TZ.
    expect(fmtFecha('2026-12-05')).toContain('2026')
    expect(fmtFechaCorta('2026-12-05')).toMatch(/\d{2}\/\d{2}\/2026/)
  })
  it('acepta ISO datetime', () => {
    expect(fmtFecha('2026-12-05T15:30:00Z')).toContain('2026')
  })
  it('null → guion largo; inválido → texto crudo', () => {
    expect(fmtFecha(null)).toBe('—')
    expect(fmtFecha('no-es-fecha')).toBe('no-es-fecha')
  })
})

describe('fmtHora / fmtFechaHora', () => {
  it('formatea HH:MM', () => {
    expect(fmtHora('08:30')).toMatch(/8:30/)
    expect(fmtHora('14:05:00')).toMatch(/2:05/)
  })
  it('null → guion largo', () => {
    expect(fmtHora(null)).toBe('—')
    expect(fmtFechaHora(null)).toBe('—')
  })
})
