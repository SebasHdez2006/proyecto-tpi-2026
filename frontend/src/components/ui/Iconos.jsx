/**
 * Iconos SVG inline para la navegación inferior y el catálogo de componentes.
 *
 * Estilo feather-icons (trazo de 1.8px, currentColor, linecap redondo),
 * licencia MIT. Se dibujan inline — no hay archivos .svg que descargar y
 * heredan el color del texto del botón, así cambian con el tema claro/oscuro.
 *
 * `PATHS` mapea nombre → elementos SVG (<path>/<rect>/<circle>); `Icono`
 * los envuelve en un <svg> accesible (aria-hidden: el nombre accesible lo
 * da el <span> de texto junto al icono).
 */

/** name → contenido SVG (paths en viewBox 0 0 24 24). */
const PATHS = {
  inicio: ( // casa
    <>
      <path d="M3 9.5 12 3l9 6.5" />
      <path d="M5 9.5V20a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V9.5" />
      <path d="M9.5 21v-6h5v6" />
    </>
  ),
  expediente: ( // documento con foto (expediente del titular)
    <>
      <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
      <path d="M14 2v6h6" />
      <circle cx="12" cy="13" r="2.2" />
      <path d="M9.5 17.5c.6-1.4 1.5-2 2.5-2s1.9.6 2.5 2" />
    </>
  ),
  foto: ( // cámara
    <>
      <path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z" />
      <circle cx="12" cy="13" r="4" />
    </>
  ),
  carne: ( // tarjeta con banda y foto (carné)
    <>
      <rect x="2.5" y="5" width="19" height="14" rx="2.5" />
      <path d="M2.5 10h19" />
      <circle cx="7" cy="14.5" r="1.4" />
      <path d="M11 14.5h6" />
    </>
  ),
  citas: ( // calendario con puntos (citas)
    <>
      <rect x="3" y="4.5" width="18" height="17" rx="2" />
      <path d="M16 2.5v4M8 2.5v4M3 9.5h18" />
      <path d="M8.5 14h.01M12 14h.01M15.5 14h.01M8.5 17h.01M12 17h.01" />
    </>
  ),
  carta: ( // documento con líneas (carta de egresado)
    <>
      <path d="M14 2.5H6a2 2 0 0 0-2 2v15a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8.5z" />
      <path d="M14 2.5v6h6" />
      <path d="M9 13h6M9 16.5h6" />
    </>
  ),
  titulares: ( // dos personas (directorio de titulares)
    <>
      <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" />
      <circle cx="9" cy="7" r="4" />
      <path d="M23 21v-2a4 4 0 0 0-3-3.9M16 3.1a4 4 0 0 1 0 7.8" />
    </>
  ),
  'fotos-staff': ( // imagen con check (gestión de fotos)
    <>
      <rect x="3" y="3" width="18" height="18" rx="2" />
      <circle cx="8.6" cy="8.6" r="1.6" />
      <path d="M21 15.5 16.5 11l-9 8.5" />
      <path d="m14.5 13.5 2 2 3.5-3.5" />
    </>
  ),
  generar: ( // impresora (generar carné)
    <>
      <path d="M6 9V3h12v6" />
      <path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2" />
      <rect x="6" y="14" width="12" height="7" rx="1" />
    </>
  ),
  'carta-staff': ( // documento con check (emitir carta)
    <>
      <path d="M14 2.5H6a2 2 0 0 0-2 2v15a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8.5z" />
      <path d="M14 2.5v6h6" />
      <path d="m9.5 15.5 2 2 4-4" />
    </>
  ),
  entorno: ( // engranaje (configuración del entorno)
    <>
      <circle cx="12" cy="12" r="3" />
      <path d="M19.4 15a1.7 1.7 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.7 1.7 0 0 0-1.82-.33 1.7 1.7 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.7 1.7 0 0 0 9 19.4a1.7 1.7 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.7 1.7 0 0 0 .33-1.82 1.7 1.7 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.7 1.7 0 0 0 4.6 9a1.7 1.7 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.7 1.7 0 0 0 1.82.33H9a1.7 1.7 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.7 1.7 0 0 0 1 1.51 1.7 1.7 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.7 1.7 0 0 0-.33 1.82V9a1.7 1.7 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.7 1.7 0 0 0-1.51 1z" />
    </>
  ),
  bitacora: ( // lista con viñetas (bitácora de auditoría)
    <>
      <path d="M8 6h13M8 12h13M8 18h13" />
      <path d="M3.5 6h.01M3.5 12h.01M3.5 18h.01" />
    </>
  ),
  mas: ( // tres puntos (botón "Más")
    <>
      <circle cx="5" cy="12" r="1.6" />
      <circle cx="12" cy="12" r="1.6" />
      <circle cx="19" cy="12" r="1.6" />
    </>
  ),
}

/**
 * Renderiza un icono por nombre.
 * @param {string} nombre - clave en PATHS (los desconocidos caen a 'mas').
 * @param {number} [size=22] - lado del svg en px.
 * @param {string} [className] - clases CSS extra.
 */
export function Icono({ nombre, size = 22, className = '' }) {
  return (
    <svg
      className={className}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      {PATHS[nombre] || PATHS.mas}
    </svg>
  )
}

/** Icono por clave de vista para la barra inferior y el panel "Más". */
export const VISTA_ICONO = {
  inicio: 'inicio',
  expediente: 'expediente',
  foto: 'foto',
  carne: 'carne',
  citas: 'citas',
  carta: 'carta',
  titulares: 'titulares',
  'fotos-staff': 'fotos-staff',
  generar: 'generar',
  'carta-staff': 'carta-staff',
  entorno: 'entorno',
  bitacora: 'bitacora',
}
