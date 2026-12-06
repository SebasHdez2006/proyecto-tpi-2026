#!/usr/bin/env node
// Runner local de las regresiones de UI (tests/ui/*.func.js).
//
// Los .func.js son funciones `async (page) => {...}` pensadas para Playwright
// MCP. Este runner las ejecuta tal cual con Playwright local: levanta
// `vite preview` (:4173) sobre frontend/dist, abre Chromium headless y evalúa
// cada archivo. Siguen siendo válidas para MCP: no se modifican.
//
//   node tests/ui/run.mjs                 # e2e-vistas, nav-movil, axe-vistas, axe-movil
//   node tests/ui/run.mjs e2e-vistas      # solo una (nombre sin .func.js)
//   node tests/ui/run.mjs --todas         # incluye capturas-manual (reescribe docs/img)
//   node tests/ui/run.mjs --headed        # con ventana, para depurar
//
// Requisitos (una vez): cd frontend && npm ci && npx playwright install chromium
// Sale con código 1 si hay errores de página o violaciones axe critical/serious.
import { spawn } from 'node:child_process'
import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const AQUI = dirname(fileURLToPath(import.meta.url))
const ROOT = resolve(AQUI, '..', '..')
const FRONTEND = join(ROOT, 'frontend')
const SALIDA = join(AQUI, '.salida')
const PUERTO = 4173
const BASE = `http://localhost:${PUERTO}/`
// axe-core se inyecta por CDN en las suites; aquí se intercepta esa URL y se
// sirve la copia local de node_modules (la regresión no depende de internet).
const AXE_CDN = /cdnjs\.cloudflare\.com\/ajax\/libs\/axe-core\/.*\/axe\.min\.js/
const POR_DEFECTO = ['e2e-vistas', 'nav-movil', 'axe-vistas', 'axe-movil']
const GRAVES = new Set(['critical', 'serious'])

const args = process.argv.slice(2)
const headed = args.includes('--headed')
const todas = args.includes('--todas')
const pedidas = args.filter((a) => !a.startsWith('--')).map((a) => a.replace(/\.func\.js$/, ''))

// Playwright se resuelve desde frontend/node_modules (dependencia del proyecto).
const require = createRequire(join(FRONTEND, 'package.json'))
let chromium, axeSrc
try {
  ({ chromium } = require('playwright'))
  axeSrc = readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8')
} catch {
  console.error('Falta Playwright: cd frontend && npm ci && npx playwright install chromium')
  process.exit(2)
}
if (!existsSync(join(FRONTEND, 'dist', 'index.html'))) {
  console.error('Falta frontend/dist: cd frontend && npm run build')
  process.exit(2)
}

const disponibles = readdirSync(AQUI).filter((f) => f.endsWith('.func.js')).map((f) => f.replace(/\.func\.js$/, ''))
const suites = pedidas.length ? pedidas : todas ? disponibles : POR_DEFECTO
for (const s of suites) {
  if (!disponibles.includes(s)) {
    console.error(`No existe tests/ui/${s}.func.js (disponibles: ${disponibles.join(', ')})`)
    process.exit(2)
  }
}

// ¿El preview de vite ya responde? Permite reutilizar uno que el dev haya
// levantado a mano en vez de arrancar otro.
async function responde() {
  try { return (await fetch(BASE)).ok } catch { return false }
}

// Levanta `vite preview` en :4173 (sirve frontend/dist como lo haría nginx).
// Devuelve el proceso hijo para matarlo al final, o null si ya había uno.
async function levantarPreview() {
  if (await responde()) return null          // ya hay un preview: se reutiliza
  const vite = join(FRONTEND, 'node_modules', 'vite', 'bin', 'vite.js')
  const proc = spawn(process.execPath, [vite, 'preview', '--port', String(PUERTO), '--strictPort'],
    { cwd: FRONTEND, stdio: 'ignore' })
  for (let i = 0; i < 60; i++) {
    if (await responde()) return proc
    await new Promise((r) => setTimeout(r, 500))
  }
  proc.kill()
  throw new Error(`vite preview no respondió en ${BASE}`)
}

// Problemas que hacen fallar una suite, a partir del resumen que devuelve.
// Cada .func.js devuelve un objeto libre; aquí se buscan `errores` (array de
// strings) y violaciones axe con impact critical/serious en cualquier nivel.
function problemas(resumen) {
  const out = []
  if (Array.isArray(resumen?.errores)) out.push(...resumen.errores)
  const visitar = (clave, v) => {
    if (Array.isArray(v)) {
      for (const x of v) {
        if (x && GRAVES.has(x.impact)) out.push(`axe ${clave}: ${x.id} (${x.impact}, ${x.nodes} nodo(s))`)
      }
    } else if (v && typeof v === 'object') {
      for (const [k, w] of Object.entries(v)) visitar(clave ? `${clave}.${k}` : k, w)
    }
  }
  visitar('', resumen)
  return out
}

mkdirSync(SALIDA, { recursive: true })
const preview = await levantarPreview()
const browser = await chromium.launch({ headless: !headed })
// Intercepta la URL del CDN de axe en cada contexto nuevo y sirve la copia local.
const newContext = browser.newContext.bind(browser)
browser.newContext = async (opts) => {
  const ctx = await newContext(opts)
  await ctx.route(AXE_CDN, (route) => route.fulfill({ contentType: 'application/javascript', body: axeSrc }))
  return ctx
}

// Las capturas con ruta relativa (tests/ui/screenshots/…, docs/img/…) caen en
// tests/ui/.salida/ para no reescribir archivos versionados; --todas las deja en su sitio.
if (!todas) {
  for (const d of ['tests/ui/screenshots', 'docs/img']) mkdirSync(join(SALIDA, d), { recursive: true })
  process.chdir(SALIDA)
} else {
  process.chdir(ROOT)
}

let fallidas = 0
const informe = {}
for (const nombre of suites) {
  const inicio = Date.now()
  const ctx = await newContext()
  const page = await ctx.newPage()
  let resumen, fallos
  try {
    // El .func.js es una expresión `async (page) => {...}`: se evalúa y se invoca.
    const fn = (0, eval)(`(${readFileSync(join(AQUI, `${nombre}.func.js`), 'utf8')}\n)`)
    resumen = await fn(page)
    fallos = problemas(resumen)
  } catch (e) {
    fallos = [`excepción: ${e.message.split('\n')[0]}`]
  }
  await ctx.close().catch(() => {})
  informe[nombre] = { ok: fallos.length === 0, fallos, resumen }
  const seg = ((Date.now() - inicio) / 1000).toFixed(1)
  console.log(`${fallos.length ? 'XX' : 'ok'}  ${nombre} (${seg}s)`)
  for (const f of fallos) console.log(`      ${f}`)
  if (fallos.length) fallidas++
}

writeFileSync(join(SALIDA, 'resumen.json'), JSON.stringify(informe, null, 2))
await browser.close()
if (preview) preview.kill()
console.log(`${suites.length - fallidas}/${suites.length} suites de UI en verde — detalle: tests/ui/.salida/resumen.json`)
process.exit(fallidas ? 1 : 0)
