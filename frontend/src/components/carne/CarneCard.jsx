import { useEffect, useState } from 'react'
import QRCode from 'qrcode'
import FotoImg from '../ui/FotoImg.jsx'
import './CarneCard.css'

const TRAMITE_LABEL = { EMISION: 'Emisión', RENOVACION: 'Renovación' }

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

function CarneFront({ carne, qr }) {
  return (
    <div className="carnet-front-bg">
      <div className="carnet-stripe">
        <div>
          <div className="carnet-university">Universidad Experimental</div>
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

// Hoja de impresión a tamaño real CR80 (85.6 × 54 mm), solo el frente.
function CarnePrintSheet({ carne, qr }) {
  return (
    <div className="carnet-print-sheet" aria-hidden="true">
      <div style={{ display: 'flex', height: '100%', flexDirection: 'column' }}>
        <div style={{ flex: '0 0 26%', background: '#B01218', color: '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <div style={{ fontFamily: 'var(--font-serif)', fontWeight: 600, fontSize: '8pt', letterSpacing: '0.14em' }}>
            UNIVERSIDAD EXPERIMENTAL
          </div>
        </div>
        <div style={{ flex: 1, display: 'flex', gap: '2mm', padding: '1.6mm 2mm', minHeight: 0 }}>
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
          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
            {qr && <img src={qr} alt="" style={{ width: '17mm', height: '17mm' }} />}
          </div>
        </div>
      </div>
    </div>
  )
}

export default function CarneCard({ carne }) {
  const qr = useQr(carne?.datos_qr)
  const [reverso, setReverso] = useState(false)
  const [mostrar, setMostrar] = useState(false)

  if (!carne) return null

  const alternar = () => setReverso((v) => !v)
  const onKey = (e) => {
    if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); alternar() }
  }

  return (
    <div className="carnet-scene">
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

      <div className="carnet-actions no-print">
        <button type="button" className="btn btn-outline-secondary btn-sm" onClick={alternar}>
          {reverso ? 'Ver frente' : 'Ver reverso'}
        </button>
        <button type="button" className="btn btn-outline-secondary btn-sm" onClick={() => setMostrar(true)}>
          Modo mostrar
        </button>
      </div>
      <p className="carnet-hint no-print">Toca el carné para ver el reverso.</p>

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

      <CarnePrintSheet carne={carne} qr={qr} />
    </div>
  )
}
