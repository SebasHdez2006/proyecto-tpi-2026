#!/usr/bin/env node
/**
 * Chequeo de contraste WCAG 2.x sobre los tokens de frontend/src/styles/tokens.css
 * (plan-rediseno-ui-ux.md §14.1). Falla con exit 1 si algún par baja del umbral:
 * texto ≥ 4.5:1 · texto grande/bordes de control/iconos ≥ 3:1.
 *
 * Uso: node tests/ui/contraste.mjs
 */
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { dirname, join } from 'node:path'

const raiz = join(dirname(fileURLToPath(import.meta.url)), '..', '..')
const css = readFileSync(join(raiz, 'frontend/src/styles/tokens.css'), 'utf8')

// ---------- Parser mínimo de custom properties ----------
// Extrae el contenido {...} del primer bloque que empieza con `selector`.
function bloque(selector) {
  const i = css.indexOf(selector)
  if (i < 0) throw new Error(`No se encontró el bloque ${selector}`)
  const ini = css.indexOf('{', i)
  let prof = 0
  for (let fin = ini; fin < css.length; fin++) {
    if (css[fin] === '{') prof++
    else if (css[fin] === '}') {
      prof--
      if (prof === 0) return css.slice(ini + 1, fin)
    }
  }
  throw new Error(`Bloque sin cerrar: ${selector}`)
}

// {--token: valor} de un bloque CSS.
function tokensDe(selector) {
  const out = {}
  for (const m of bloque(selector).matchAll(/(--[\w-]+)\s*:\s*([^;]+);/g)) {
    out[m[1]] = m[2].trim()
  }
  return out
}

// Tema claro: tokens definidos en :root y :root[data-theme='light'].
// Como ambos selectores comparten valores, basta leer el primero que aparezca
// por token; los del bloque dark se leen aparte.
function fusionar(...bloques) {
  const out = {}
  for (const b of bloques) Object.assign(out, tokensDe(b))
  return out
}

const claro = fusionar(':root,', ":root[data-theme='light']")
const oscuro = { ...claro, ...tokensDe(":root[data-theme='dark']") }

// Resuelve var(--x) anidadas hasta llegar a un literal (con guarda anti-ciclos).
function resolver(tokens, nombre, vistos = new Set()) {
  const v = tokens[nombre]
  if (v == null) throw new Error(`Token no definido: ${nombre}`)
  const ref = v.match(/^var\((--[\w-]+)\)$/)
  if (ref) {
    if (vistos.has(nombre)) throw new Error(`Referencia circular: ${nombre}`)
    vistos.add(nombre)
    return resolver(tokens, ref[1], vistos)
  }
  return v
}

// Token -> #RRGGBB (expande #RGB si hace falta).
function aHex(tokens, nombre) {
  const v = resolver(tokens, nombre)
  const hex = v.match(/^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$/)
  if (!hex) throw new Error(`${nombre} no es hex: ${v}`)
  let h = hex[1]
  if (h.length === 3) h = h.split('').map((c) => c + c).join('')
  return `#${h.toUpperCase()}`
}

// ---------- Contraste WCAG ----------
// Luminancia relativa (WCAG 2.x) de un color #RRGGBB.
const lum = (hex) => {
  const c = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255)
    .map((v) => (v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4)))
  return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
}
// Ratio de contraste (L1+0.05)/(L2+0.05), siempre ≥ 1.
const ratio = (a, b) => {
  const [hi, lo] = [lum(a), lum(b)].sort((x, y) => y - x)
  return (hi + 0.05) / (lo + 0.05)
}

// ---------- Casos ----------
const TEXTO = 4.5, CONTROL = 3.0
// [tema, frente, fondo, umbral, descripción] — cubre texto, controles y estados.
const casos = [
  // [tema, frente, fondo, umbral, descripción]
  ['claro', '--text', '--bg', TEXTO, 'texto principal / mesa'],
  ['claro', '--text', '--paper', TEXTO, 'texto principal / papel'],
  ['claro', '--text-2', '--bg', TEXTO, 'texto secundario / mesa'],
  ['claro', '--text-2', '--paper', TEXTO, 'texto secundario / papel'],
  ['claro', '--text-3', '--bg', TEXTO, 'texto terciario / mesa'],
  ['claro', '--text-3', '--paper', TEXTO, 'texto terciario / papel'],
  ['claro', '--accent-text', '--bg', TEXTO, 'enlaces / mesa'],
  ['claro', '--accent-text', '--paper', TEXTO, 'enlaces / papel'],
  ['claro', '--accent-on', '--accent', TEXTO, 'botón primario'],
  ['claro', '--accent-hover-on', '--accent-hover', TEXTO, 'botón primario hover'],
  ['claro', '--accent-press-on', '--accent-press', TEXTO, 'botón primario activo'],
  ['claro', '--border-ctl', '--bg', CONTROL, 'borde de control / mesa'],
  ['claro', '--border-ctl', '--paper', CONTROL, 'borde de control / papel'],
  ['claro', '--ok', '--paper', TEXTO, 'éxito (chip) / papel'],
  ['claro', '#FFFFFF', '--ok-fill', TEXTO, 'botón éxito'],
  ['claro', '--warn', '--paper', TEXTO, 'aviso (chip) / papel'],
  ['claro', '#FFFFFF', '--warn-fill', TEXTO, 'botón aviso'],
  ['claro', '--danger', '--danger-bg', TEXTO, 'error / fondo error'],
  ['claro', '#FFFFFF', '--danger-fill', TEXTO, 'botón peligro'],
  ['claro', '--info', '--bg', TEXTO, 'info / mesa'],
  ['claro', '--admin', '--bg', TEXTO, 'admin / mesa'],

  ['oscuro', '--text', '--bg', TEXTO, 'texto principal / mesa'],
  ['oscuro', '--text', '--paper', TEXTO, 'texto principal / papel'],
  ['oscuro', '--text-2', '--bg', TEXTO, 'texto secundario / mesa'],
  ['oscuro', '--text-2', '--paper', TEXTO, 'texto secundario / papel'],
  ['oscuro', '--text-3', '--bg', TEXTO, 'texto terciario / mesa'],
  ['oscuro', '--text-3', '--paper', TEXTO, 'texto terciario / papel'],
  ['oscuro', '--accent-text', '--bg', TEXTO, 'enlaces / mesa'],
  ['oscuro', '--accent-text', '--paper', TEXTO, 'enlaces / papel'],
  ['oscuro', '--accent-on', '--accent', TEXTO, 'botón primario'],
  ['oscuro', '--accent-hover-on', '--accent-hover', TEXTO, 'botón primario hover'],
  ['oscuro', '--accent-press-on', '--accent-press', TEXTO, 'botón primario activo'],
  ['oscuro', '--border-ctl', '--bg', CONTROL, 'borde de control / mesa'],
  ['oscuro', '--border-ctl', '--paper', CONTROL, 'borde de control / papel'],
  ['oscuro', '--ok', '--bg', TEXTO, 'éxito (chip) / mesa'],
  ['oscuro', '--ok', '--paper', TEXTO, 'éxito (chip) / papel'],
  ['oscuro', '#FFFFFF', '--ok-fill', TEXTO, 'botón éxito'],
  ['oscuro', '--warn', '--bg', TEXTO, 'aviso (chip) / mesa'],
  ['oscuro', '#FFFFFF', '--warn-fill', TEXTO, 'botón aviso'],
  ['oscuro', '--danger', '--bg', TEXTO, 'error / mesa'],
  ['oscuro', '--danger', '--paper', TEXTO, 'error / papel'],
  ['oscuro', '#FFFFFF', '--danger-fill', TEXTO, 'botón peligro'],
  ['oscuro', '--info', '--bg', TEXTO, 'info / mesa'],
  ['oscuro', '--admin', '--bg', TEXTO, 'admin / mesa'],
]

// ---------- Ejecución ----------
let fallos = 0
const temas = { claro, oscuro }
for (const [tema, frente, fondo, umbral, desc] of casos) {
  const tokens = temas[tema]
  const f = frente.startsWith('#') ? frente : aHex(tokens, frente)
  const b = aHex(tokens, fondo)
  const r = ratio(f, b)
  const ok = r >= umbral
  if (!ok) fallos++
  console.log(
    `${ok ? 'OK  ' : 'FAIL'} ${tema.padEnd(6)} ${desc.padEnd(34)} ` +
    `${f} sobre ${b} = ${r.toFixed(2)}:1 (mín ${umbral}:1)`
  )
}
console.log(fallos ? `\n${fallos} par(es) bajo el umbral WCAG` : '\nTodos los pares cumplen WCAG 2.x')
process.exit(fallos ? 1 : 0)
