/**
 * Formateadores de fecha, hora e importes para la interfaz.
 *
 * Convención del proyecto (§8.4 del plan de rediseño):
 * - Idioma: español de El Salvador ('es-SV').
 * - Zona horaria: America/El_Salvador (UTC-6, sin horario de verano).
 * - Moneda: USD para los aranceles y cuotas.
 *
 * Todas las funciones devuelven '—' (em-dash) cuando el valor es nulo o
 * inválido — nunca 'Invalid Date' ni 'NaN' en pantalla.
 */

/** Zona horaria de referencia para todas las fechas mostradas. */
const TZ = 'America/El_Salvador'

// Formatters precreados (Intl.DateTimeFormat es costoso de instanciar):
// uno por estilo de salida que usa la app.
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

/**
 * Normaliza un valor fecha a objeto Date en TZ El Salvador.
 *
 * Acepta 'YYYY-MM-DD' (fecha de pared: se fija a mediodía para que el
 * timezone no la desplace al día anterior), ISO datetime completo o Date.
 *
 * @param {string|Date} v - fecha a parsear.
 * @returns {Date|string} Date válido o el valor original si no parsea.
 */
function aFecha(v) {
  if (!v) return null
  const d = v instanceof Date ? v : new Date(v.length === 10 ? `${v}T12:00:00` : v)
  return Number.isNaN(d.getTime()) ? v : d
}

/**
 * Fecha en formato largo: "6 dic 2026" (es-SV).
 * @param {string|Date} v - 'YYYY-MM-DD', ISO datetime o Date.
 * @returns {string} fecha formateada o '—' si es nula.
 */
export function fmtFecha(v) {
  if (!v) return '—'
  const d = aFecha(v)
  return d instanceof Date ? dfFechaLarga.format(d) : String(v)
}

/**
 * Fecha en formato corto: "06/12/2026" (es-SV, dd/mm/aaaa).
 * @param {string|Date} v - fecha a formatear.
 * @returns {string} fecha corta o '—' si es nula.
 */
export function fmtFechaCorta(v) {
  if (!v) return '—'
  const d = aFecha(v)
  return d instanceof Date ? dfFechaCorta.format(d) : String(v)
}

/**
 * Hora en formato "8:00 a. m." (es-SV, 12h).
 *
 * La hora de pared de El Salvador es UTC-6 fija (sin DST): se construye el
 * Date con el offset -06:00 explícito para que el resultado no dependa de
 * la zona horaria del navegador del usuario.
 *
 * @param {string} v - hora 'HH:MM' o 'HH:MM:SS' (de la API, TIME de Postgres).
 * @returns {string} hora formateada o '—' si es nula.
 */
export function fmtHora(v) {
  if (!v) return '—'
  const s = String(v)
  const d = new Date(`2000-01-01T${s.length === 5 ? s + ':00' : s}-06:00`)
  return Number.isNaN(d.getTime()) ? s.slice(0, 5) : dfHora.format(d)
}

/**
 * Fecha y hora combinadas: "6 dic 2026, 8:00 a. m." (es-SV).
 * @param {string|Date} v - ISO datetime o Date.
 * @returns {string} fecha+hora o '—' si es nula.
 */
export function fmtFechaHora(v) {
  if (!v) return '—'
  const d = v instanceof Date ? v : new Date(v)
  return Number.isNaN(d.getTime()) ? String(v) : dfFechaHora.format(d)
}

/**
 * Importe en USD: "$25.00" (es-SV).
 * @param {number|string} v - monto numérico.
 * @returns {string} moneda formateada o '—' si es nulo/vacío.
 */
export function fmtImporte(v) {
  if (v == null || v === '') return '—'
  return new Intl.NumberFormat('es-SV', { style: 'currency', currency: 'USD' }).format(Number(v))
}
