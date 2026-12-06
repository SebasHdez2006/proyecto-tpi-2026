// Formatos de fecha e importes según §8.4 del plan de rediseño:
// español de El Salvador, America/El_Salvador, USD.

const TZ = 'America/El_Salvador'

const dfFechaLarga = new Intl.DateTimeFormat('es-SV', {
  day: 'numeric', month: 'short', year: 'numeric', timeZone: TZ,
})
const dfFechaCorta = new Intl.DateTimeFormat('es-SV', {
  day: '2-digit', month: '2-digit', year: 'numeric', timeZone: TZ,
})
const dfHora = new Intl.DateTimeFormat('es-SV', {
  hour: 'numeric', minute: '2-digit', hour12: true, timeZone: TZ,
})
const dfFechaHora = new Intl.DateTimeFormat('es-SV', {
  day: 'numeric', month: 'short', year: 'numeric',
  hour: 'numeric', minute: '2-digit', hour12: true, timeZone: TZ,
})

// Acepta 'YYYY-MM-DD', ISO datetime o Date.
export function fmtFecha(v) {
  if (!v) return '—'
  const d = v instanceof Date ? v : new Date(v.length === 10 ? `${v}T12:00:00` : v)
  return Number.isNaN(d.getTime()) ? String(v) : dfFechaLarga.format(d)
}

export function fmtFechaCorta(v) {
  if (!v) return '—'
  const d = v instanceof Date ? v : new Date(v.length === 10 ? `${v}T12:00:00` : v)
  return Number.isNaN(d.getTime()) ? String(v) : dfFechaCorta.format(d)
}

export function fmtHora(v) {
  if (!v) return '—'
  const s = String(v)
  // Hora de pared de El Salvador (UTC-6, sin horario de verano): se fija el
  // desfase para que no dependa de la zona horaria del navegador.
  const d = new Date(`2000-01-01T${s.length === 5 ? s + ':00' : s}-06:00`)
  return Number.isNaN(d.getTime()) ? s.slice(0, 5) : dfHora.format(d)
}

export function fmtFechaHora(v) {
  if (!v) return '—'
  const d = v instanceof Date ? v : new Date(v)
  return Number.isNaN(d.getTime()) ? String(v) : dfFechaHora.format(d)
}

export function fmtImporte(v) {
  if (v == null || v === '') return '—'
  return new Intl.NumberFormat('es-SV', { style: 'currency', currency: 'USD' }).format(Number(v))
}
