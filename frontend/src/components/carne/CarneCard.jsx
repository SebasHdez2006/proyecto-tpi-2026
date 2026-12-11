/**
 * CarneCard — el carné institucional renderizado como tarjeta 3D.
 *
 * Estructura:
 * - Frente (CarneFront): banda institucional, foto del titular, nombre,
 *   identificador, código del carné, fecha de vencimiento y QR de verificación.
 * - Reverso (CarneBack): texto legal "personal e intransferible", QR grande,
 *   código y vigencia — lo que se muestra a quien verifica el documento.
 * - CarnePrintSheet: versión de impresión a tamaño real CR80 (85.6×54 mm),
 *   solo el frente, con medidas en mm — oculta en pantalla (solo @media print).
 *
 * Interacciones:
 * - Click/Enter/Espacio sobre la tarjeta → voltea frente/reverso (flip 3D CSS).
 * - "Modo mostrar": overlay a pantalla completa con el frente grande, para
 *   acercar el dispositivo a quien verifica el QR (ventanilla).
 *
 * El QR se genera en cliente con la librería `qrcode` a partir de
 * carne.datos_qr (payload que el backend emite: URL de verificación + firma).
 */
import { useEffect, useState } from 'react'
import QRCode from 'qrcode'
import FotoImg from '../ui/FotoImg.jsx'
import './CarneCard.css'

/** Etiquetas en español para el tipo de trámite del carné. */
const TRAMITE_LABEL = { EMISION: 'Emisión', RENOVACION: 'Renovación' }

/**
 * Hook: convierte el payload `datos_qr` en un dataURL PNG del QR.
 * Se regenera cada vez que cambia datos_qr (otro carné → otro QR).
 * @param {string} datosQr - contenido a codificar (viene del backend).
 * @returns {string|null} dataURL de la imagen QR, o null mientras genera.
 */
function useQr(datosQr) {
  const [qr, setQr] = useState(null)
  useEffect(() => {
    setQr(null)
    if (datosQr) {
      QRCode.toDataURL(datosQr, { width: 200, margin: 1 })
        .then(setQr).catch(() => {})
    }
  }, [datosQr])
  return qr
}

/**
 * Cara frontal del carné: identidad del titular + QR pequeño.
 * Diseño tipo credencial: banda superior institucional, foto a la izquierda,
 * datos a la derecha, QR abajo a la derecha.
 */
function CarneFront({ carne, qr }) {
  return (
    <div className="carnet-front-bg">
      <div className="carnet-stripe">
        <div>
          <img className="carnet-emblem" src="/img/minerva-ues.png" alt="" />
          <div className="carnet-university">Universidad de El Salvador</div>
          <div className="carnet-doc-type">Carné institucional</div>
        </div>
      </div>
      <div className="carnet-body">
        <div className="carnet-photo">
          {carne.fotografia_id
            ? <FotoImg fid={carne.fotografia_id} alt={`Fotografía de ${carne.titular || 'titular'}`} style={{ width: '100%', height: '100%' }} />
            : <span>Sin foto</span>}
        </div>
        <div className="carnet-info">
          <div>
            <div className="carnet-name">{carne.titular || 'Titular'}</div>
            <div className="carnet-sub">
              {carne.identificador}
              {carne.tipo_tramite ? ` · ${TRAMITE_LABEL[carne.tipo_tramite] || carne.tipo_tramite}` : ''}
            </div>
          </div>
          <div>
            <div className="carnet-codigo">{carne.codigo}</div>
            <div className="carnet-meta">
              Vence: {carne.fecha_vencimiento}
            </div>
          </div>
        </div>
        <div className="carnet-qr">
          {qr && <img src={qr} alt={`Código QR del carné ${carne.codigo}`} />}
          <div className="carnet-qr-caption">Escanee para verificar</div>
        </div>
      </div>
    </div>
  )
}

/**
 * Cara trasera del carné: lo que ve quien verifica el documento.
 * QR grande + código legible + leyenda legal de uso personal.
 */
function CarneBack({ carne, qr }) {
  return (
    <div className="carnet-back-inner">
      <div className="carnet-back-title">Carné institucional</div>
      <div className="carnet-back-rule" />
      <div className="carnet-back-qr">
        {qr && <img src={qr} alt={`Código QR del carné ${carne.codigo}`} />}
      </div>
      <div className="carnet-back-codigo">{carne.codigo}</div>
      <div className="carnet-back-vigencia">Válido hasta {carne.fecha_vencimiento}</div>
      <div className="carnet-back-text">
        Este documento es personal e intransferible. En caso de pérdida,
        extravío o uso indebido, repórtelo en la unidad correspondiente.
      </div>
    </div>
  )
}

/**
 * Hoja de impresión a tamaño real CR80 (85.6 × 54 mm), solo el frente.
 *
 * Se renderiza SIEMPRE en el DOM pero con aria-hidden y fuera de pantalla
 * (clase carnet-print-sheet); @media print la hace visible y oculta el
 * resto, de modo que window.print() produce el carné físico a medida real
 * — así la impresora lo corta al tamaño estándar de credencial.
 */
function CarnePrintSheet({ carne, qr }) {
  return (
    <div className="carnet-print-sheet" aria-hidden="true">
      <div style={{ display: 'flex', height: '100%', flexDirection: 'column' }}>
        {/* Banda institucional: 26% del alto de la tarjeta (54 mm CR80). */}
        <div style={{ flex: '0 0 26%', background: '#AE152D', color: '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '1.5mm' }}>
            <img src="/img/minerva-ues.png" alt="" style={{ height: '5mm', width: 'auto' }} />
            <span style={{ fontFamily: 'var(--font-serif)', fontWeight: 600, fontSize: '8pt', letterSpacing: '0.14em' }}>
              UNIVERSIDAD DE EL SALVADOR
            </span>
          </div>
        </div>
        <div style={{ flex: 1, display: 'flex', gap: '2mm', padding: '1.6mm 2mm', minHeight: 0 }}>
          {/* Foto 17 mm de ancho — proporción tipo credencial. */}
          <div style={{ width: '17mm', height: '100%', borderRadius: '1mm', background: '#E9EBEE', overflow: 'hidden', flexShrink: 0 }}>
            {carne.fotografia_id && <FotoImg fid={carne.fotografia_id} alt="" style={{ width: '100%', height: '100%' }} />}
          </div>
          <div style={{ flex: 1, minWidth: 0, display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
            <div>
              <div style={{ fontFamily: 'var(--font-serif)', fontWeight: 600, fontSize: '8.5pt', textTransform: 'uppercase', lineHeight: 1.15 }}>
                {carne.titular}
              </div>
              <div style={{ fontSize: '6.5pt', color: '#5F6269' }}>
                {carne.identificador}
                {carne.tipo_tramite ? ` · ${TRAMITE_LABEL[carne.tipo_tramite] || carne.tipo_tramite}` : ''}
              </div>
            </div>
            <div>
              <div style={{ fontSize: '10pt', fontWeight: 700, letterSpacing: '0.05em', fontVariantNumeric: 'tabular-nums' }}>
                {carne.codigo}
              </div>
              <div style={{ fontSize: '6pt', color: '#5F6269' }}>Vence: {carne.fecha_vencimiento}</div>
            </div>
          </div>
          {/* QR 17×17 mm — legible a la distancia de verificación. */}
          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
            {qr && <img src={qr} alt="" style={{ width: '17mm', height: '17mm' }} />}
          </div>
        </div>
      </div>
    </div>
  )
}

/**
 * Carné institucional interactivo.
 * @param {object} carne - datos del carné emitido (titular, identificador,
 *   codigo, fotografia_id, fecha_vencimiento, datos_qr, tipo_tramite).
 */
export default function CarneCard({ carne }) {
  const qr = useQr(carne?.datos_qr)
  const [reverso, setReverso] = useState(false)   // cara visible (flip)
  const [mostrar, setMostrar] = useState(false)   // overlay pantalla completa

  if (!carne) return null

  /** Alterna frente/reverso (click y teclado comparten esta acción). */
  const alternar = () => setReverso((v) => !v)
  const onKey = (e) => {
    if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); alternar() }
  }

  return (
    <div className="carnet-scene">
      {/* Tarjeta con flip 3D: .carnet-inner rota 180° cuando .is-flipped.
          role=button + tabIndex + aria-pressed la hacen accesible por teclado. */}
      <div
        className={`carnet-card ${reverso ? 'is-flipped' : ''}`}
        role="button"
        tabIndex={0}
        aria-pressed={reverso}
        aria-label={`Carné de ${carne.titular || 'titular'}, ${carne.codigo}. Activa para ver el reverso.`}
        onClick={alternar}
        onKeyDown={onKey}
      >
        <div className="carnet-inner">
          <div className="carnet-face">
            <CarneFront carne={carne} qr={qr} />
          </div>
          <div className="carnet-face carnet-back">
            <CarneBack carne={carne} qr={qr} />
          </div>
        </div>
      </div>

      {/* Acciones no imprimibles (no-print): solo en pantalla. */}
      <div className="carnet-actions no-print">
        <button type="button" className="btn btn-outline-secondary btn-sm" onClick={alternar}>
          {reverso ? 'Ver frente' : 'Ver reverso'}
        </button>
        <button type="button" className="btn btn-outline-secondary btn-sm" onClick={() => setMostrar(true)}>
          Modo mostrar
        </button>
      </div>
      <p className="carnet-hint no-print">Toca el carné para ver el reverso.</p>

      {/* Modo mostrar: overlay con el frente a pantalla completa para que
          quien verifica el QR lo escanee acercando el dispositivo. */}
      {mostrar && (
        <div className="carnet-mostrar no-print" role="dialog" aria-modal="true" aria-label="Carné en pantalla completa">
          <button
            type="button"
            className="btn btn-outline-secondary btn-sm carnet-mostrar-close"
            onClick={() => setMostrar(false)}
            autoFocus
          >
            Cerrar
          </button>
          <div className="carnet-mostrar-scene">
            <div className="carnet-card-static">
              <CarneFront carne={carne} qr={qr} />
            </div>
          </div>
          <p className="carnet-mostrar-hint">Acerca el dispositivo a quien verifica el carné.</p>
        </div>
      )}

      {/* Hoja de impresión CR80: presente en DOM, visible solo al imprimir. */}
      <CarnePrintSheet carne={carne} qr={qr} />
    </div>
  )
}
