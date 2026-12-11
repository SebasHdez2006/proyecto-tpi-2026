/**
 * /ui — catálogo interno de componentes del sistema de diseño.
 *
 * Vista oculta (sin entrada en la navegación; accesible por ?vista=ui y
 * solo para staff). Muestra en vivo TODOS los componentes reutilizables:
 * tokens de color, tipografía, botones, badges/avisos, loading/empty,
 * paneles y paginación, pasos, formularios, iconos y el CarneCard con
 * datos de ejemplo — para validar el diseño sin tocar datos reales.
 *
 * Es la "hoja de estilos viva" del proyecto: útil en la defensa para
 * mostrar coherencia del sistema visual en ambos temas.
 */
import { useState } from 'react'
import { StatusBadge, InlineNotice, LoadingBlock, EmptyState, statusTone } from '../components/ui/Feedback.jsx'
import { PanelHeader, PaginationControls, ProcessSteps } from '../components/ui/Panel.jsx'
import { Icono } from '../components/ui/Iconos.jsx'
import CarneCard from '../components/carne/CarneCard.jsx'

// ============================================================
// /ui — catálogo interno de componentes del sistema de diseño.
// Accesible por ?vista=ui (sin entrada en la navegación).
// ============================================================

/**
 * Sección del catálogo: título + caja contenedora.
 * El id se deriva del título (minúsculas, espacios→guiones) para aria.
 */
function Seccion({ titulo, children }) {
  return (
    <section className="uicat-seccion" aria-labelledby={titulo.toLowerCase().replace(/\s+/g, '-')}>
      <h2 className="uicat-h2" id={titulo.toLowerCase().replace(/\s+/g, '-')}>{titulo}</h2>
      <div className="uicat-caja">{children}</div>
    </section>
  )
}

/**
 * Muestra de componente: caja de exhibición + etiqueta descriptiva.
 */
function Muestra({ etiqueta, children }) {
  return (
    <figure className="uicat-muestra">
      <div className="uicat-muestra-caja">{children}</div>
      <figcaption className="uicat-muestra-label">{etiqueta}</figcaption>
    </figure>
  )
}

/** Tokens semánticos mostrados como muestras de color (se adaptan al tema). */
const COLORES = [
  ['--bg', 'Fondo de app'], ['--paper', 'Papel / superficie'], ['--surface-2', 'Superficie 2'],
  ['--field', 'Campo'], ['--field-inset', 'Campo inset'],
  ['--text', 'Texto'], ['--text-2', 'Texto secundario'], ['--text-3', 'Texto terciario'],
  ['--border', 'Borde decorativo'], ['--border-ctl', 'Borde de control'],
  ['--accent', 'Acento (relleno)'], ['--accent-on', 'Texto sobre acento'],
  ['--accent-hover-on', 'Texto sobre acento hover'], ['--accent-press-on', 'Texto sobre acento activo'],
  ['--accent-text', 'Acento (texto)'], ['--accent-soft', 'Acento suave'],
  ['--ok', 'Éxito'], ['--ok-bg', 'Éxito fondo'],
  ['--warn', 'Advertencia'], ['--warn-bg', 'Advertencia fondo'],
  ['--danger', 'Peligro'], ['--danger-bg', 'Peligro fondo'],
  ['--info', 'Info'], ['--info-bg', 'Info fondo'],
]

/** Nombres de iconos disponibles (claves de PATHS en Iconos.jsx). */
const ICONOS = Object.keys({
  inicio: 1, expediente: 1, foto: 1, carne: 1, citas: 1, carta: 1,
  titulares: 1, 'fotos-staff': 1, generar: 1, 'carta-staff': 1,
  entorno: 1, bitacora: 1, mas: 1,
})

/** Carné de ejemplo para la sección Documentos (sin foto ni QR real). */
const CARNE_MOCK = {
  titular: 'María Fernanda Pérez López',
  identificador: 'UES-2024-01847',
  codigo: 'UES-0042-XXXX',
  fecha_vencimiento: '31/12/2026',
  datos_qr: 'ues://verificar/UES-0042-XXXX',
  fotografia_id: null,
  tipo_tramite: 'EMISION',
}

export default function UiCatalogo() {
  const [pagina, setPagina] = useState(1) // demo de PaginationControls
  const [paso, setPaso] = useState(1)     // demo de ProcessSteps

  return (
    <div className="uicat">
      <PanelHeader
        title="Componentes UI"
        description="Catálogo interno del sistema de diseño. Cambia el tema (botón «Claro/Oscuro») para ver los dos modos."
      />

      {/* Colores: cada token semántico como muestra que se adapta al tema. */}
      <Seccion titulo="Colores">
        <p className="uicat-nota">Tokens semánticos — se adaptan al tema claro/oscuro.</p>
        <div className="uicat-grid">
          {COLORES.map(([tok, nombre]) => (
            <div className="uicat-color" key={tok}>
              <span className="uicat-sw" style={{ background: `var(${tok})` }} />
              <span className="uicat-color-nombre">{nombre}</span>
              <code className="uicat-color-tok">{tok}</code>
            </div>
          ))}
        </div>
      </Seccion>

      {/* Tipografía: muestra de cada nivel (serif display, títulos, cuerpo, mono). */}
      <Seccion titulo="Tipografía">
        <div className="uicat-grid uicat-grid-col">
          <Muestra etiqueta="Display (serif) — títulos de marca"><span className="uicat-serif">Carné Institucional</span></Muestra>
          <Muestra etiqueta="h1 / título de panel"><span className="h4 mb-0">Mi expediente académico</span></Muestra>
          <Muestra etiqueta="h2 / sección"><span className="h6 mb-0 text-uppercase" style={{ letterSpacing: '.04em' }}>Datos personales</span></Muestra>
          <Muestra etiqueta="Cuerpo — 1rem / 1.55"><span>Texto de cuerpo con lectura cómoda en pantalla.</span></Muestra>
          <Muestra etiqueta="Secundario — .85rem / texto-2"><span className="uicat-sec">Texto secundario para descripciones.</span></Muestra>
          <Muestra etiqueta="Mono — identificadores y request_id"><code>ERR_CITA_DUPLICADA · req_9f2c1a</code></Muestra>
        </div>
      </Seccion>

      {/* Botones: todas las variantes y tamaños del sistema. */}
      <Seccion titulo="Botones">
        <div className="uicat-row">
          <Muestra etiqueta="btn-primary"><button type="button" className="btn btn-primary">Acción principal</button></Muestra>
          <Muestra etiqueta="btn-outline-primary"><button type="button" className="btn btn-outline-primary">Secundaria</button></Muestra>
          <Muestra etiqueta="btn-outline-secondary"><button type="button" className="btn btn-outline-secondary">Neutra</button></Muestra>
          <Muestra etiqueta="btn-danger"><button type="button" className="btn btn-danger">Destructiva</button></Muestra>
          <Muestra etiqueta="btn-success"><button type="button" className="btn btn-success">Confirmar</button></Muestra>
          <Muestra etiqueta="btn-sm"><button type="button" className="btn btn-primary btn-sm">Pequeño</button></Muestra>
          <Muestra etiqueta="Deshabilitado"><button type="button" className="btn btn-primary" disabled>Deshabilitado</button></Muestra>
        </div>
      </Seccion>

      {/* Estados y avisos: badges de estado + InlineNotice por tipo. */}
      <Seccion titulo="Estados y avisos">
        <div className="uicat-col">
          <div className="uicat-sub">StatusBadge</div>
          <div className="uicat-row">
            {['ACTIVO', 'CARGADA', 'INACTIVO', 'CANCELADA', 'EMITIDO'].map((v) => (
              <StatusBadge key={v} value={v} tone={statusTone(v)} />
            ))}
            <StatusBadge tone="info">PERSONALIZADO</StatusBadge>
          </div>
          <div className="uicat-sub">InlineNotice</div>
          <InlineNotice type="info">Información: la solicitud está en proceso de revisión.</InlineNotice>
          <InlineNotice type="success">Éxito: la cita quedó registrada.</InlineNotice>
          <InlineNotice type="warning">Advertencia: la solvencia no está disponible.</InlineNotice>
          <InlineNotice type="danger">Error: no se pudo completar la operación.</InlineNotice>
        </div>
      </Seccion>

      {/* Carga y vacío: skeleton y EmptyState con acción. */}
      <Seccion titulo="Cargando y vacío">
        <div className="uicat-col">
          <div className="uicat-sub">LoadingBlock (skeleton)</div>
          <LoadingBlock label="Cargando expediente" lines={3} />
          <div className="uicat-sub">EmptyState</div>
          <EmptyState
            title="Sin resultados"
            action={<button type="button" className="btn btn-outline-secondary btn-sm">Limpiar filtros</button>}
          >
            No hay titulares que coincidan con la búsqueda.
          </EmptyState>
        </div>
      </Seccion>

      {/* Panel y progreso: ProcessSteps interactivo, PanelHeader, paginación. */}
      <Seccion titulo="Panel y progreso">
        <div className="uicat-col">
          <div className="uicat-sub">ProcessSteps</div>
          <div className="uicat-row" style={{ alignItems: 'center' }}>
            {[0, 1, 2].map((i) => (
              <button key={i} type="button" className="btn btn-outline-secondary btn-sm" onClick={() => setPaso(i)}>
                Paso {i + 1}
              </button>
            ))}
          </div>
          <ProcessSteps steps={['Solicitud', 'Revisión', 'Entrega']} current={paso} />
          <div className="uicat-sub">PanelHeader con acciones</div>
          <div className="panel-header">
            <div>
              <h3 className="panel-title">Ejemplo de panel</h3>
              <p className="panel-description">Título con descripción y acciones a la derecha.</p>
            </div>
            <div className="d-flex align-items-center gap-2 flex-wrap">
              <button type="button" className="btn btn-primary btn-sm">Acción</button>
            </div>
          </div>
          <div className="uicat-sub">PaginationControls</div>
          <PaginationControls pagina={pagina} total={87} porPagina={10} onChange={setPagina} />
        </div>
      </Seccion>

      {/* Formularios: inputs, select, checkboxes y radios de Bootstrap. */}
      <Seccion titulo="Formularios">
        <div className="uicat-col" style={{ maxWidth: '36rem' }}>
          <div className="mb-3">
            <label className="form-label" htmlFor="uicat-input">Campo de texto</label>
            <input id="uicat-input" className="form-control" placeholder="Escribe algo…" />
          </div>
          <div className="mb-3">
            <label className="form-label" htmlFor="uicat-select">Selector</label>
            <select id="uicat-select" className="form-select">
              <option>Opción uno</option>
              <option>Opción dos</option>
            </select>
          </div>
          <div className="form-check mb-2">
            <input className="form-check-input" type="checkbox" id="uicat-check" defaultChecked />
            <label className="form-check-label" htmlFor="uicat-check">Casilla marcada</label>
          </div>
          <div className="form-check">
            <input className="form-check-input" type="radio" name="uicat-radio" id="uicat-r1" defaultChecked />
            <label className="form-check-label" htmlFor="uicat-r1">Opción A</label>
          </div>
          <div className="form-check">
            <input className="form-check-input" type="radio" name="uicat-radio" id="uicat-r2" />
            <label className="form-check-label" htmlFor="uicat-r2">Opción B</label>
          </div>
        </div>
      </Seccion>

      {/* Iconos: todos los del set de navegación. */}
      <Seccion titulo="Iconos">
        <div className="uicat-grid">
          {ICONOS.map((n) => (
            <div className="uicat-icono" key={n}>
              <Icono nombre={n} size={26} />
              <code>{n}</code>
            </div>
          ))}
        </div>
      </Seccion>

      {/* Documentos: CarneCard con datos mock (papel claro siempre). */}
      <Seccion titulo="Documentos">
        <p className="uicat-nota">Carné (siempre en papel claro, fiel al impreso) y hoja de carta.</p>
        <CarneCard carne={CARNE_MOCK} />
      </Seccion>
    </div>
  )
}
