/**
 * Utilidades varias del frontend.
 */

/**
 * Genera una idempotency_key (UUID v4) para las operaciones de emisión.
 *
 * crypto.randomUUID solo existe en contexto seguro (https/localhost);
 * en previews http o navegadores viejos se usa un fallback con timestamp +
 * dos aleatorios — suficiente como clave de idempotencia (no es secreto,
 * solo necesita ser única por intento).
 *
 * Se usa en POST /carnes y POST /cartas-egresado para que un reintento del
 * cliente devuelva el documento ya creado en vez de duplicarlo (AJ-19).
 *
 * @returns {string} UUID v4 o cadena única alternativa.
 */
export const nuevaIdemKey = () =>
  globalThis.crypto?.randomUUID?.()
  ?? `${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}${Math.random().toString(36).slice(2)}`
