import { useEffect, useState } from 'react'
import { api } from '../../api'

// Fotografía de titular: descarga el binario con la sesión y crea objectURL.
export default function FotoImg({ fid, alt = 'foto', className = '', width = 110, height = 140, style }) {
  const [url, setUrl] = useState(null)
  useEffect(() => {
    let obj = null, dead = false
    api.fotoContenido(fid).then((r) => r.blob()).then((b) => {
      obj = URL.createObjectURL(b)
      if (!dead) setUrl(obj)
    }).catch(() => {})
    return () => { dead = true; if (obj) URL.revokeObjectURL(obj) }
  }, [fid])
  const dims = { width, height, objectFit: 'cover', ...style }
  if (!url) return <div className={`foto-frame ${className}`} style={dims}>…</div>
  return <img src={url} alt={alt} className={className} style={dims} />
}
