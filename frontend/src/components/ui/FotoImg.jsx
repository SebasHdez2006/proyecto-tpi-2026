/**
 * FotoImg — muestra la fotografía de un titular.
 *
 * La foto NO es un archivo estático: vive en el almacén de fotos (filesystem
 * o S3) y solo se sirve a través de la API autenticada
 * (GET /fotos/{fid}/contenido). Este componente:
 * 1. Llama api.fotoContenido(fid) con la cookie de sesión.
 * 2. Convierte el blob a objectURL local.
 * 3. Limpia el objectURL al desmontar o cambiar de foto (evita fugas de
 *    memoria — cada objectURL retiene el blob en RAM).
 *
 * Mientras carga muestra un placeholder con marco (foto-frame) del tamaño
 * final — evita el "salto" de layout al llegar la imagen.
 */
import { useEffect, useState } from 'react'
import { api } from '../../api'

/**
 * @param {string} fid - id de la fotografía (fotos.id).
 * @param {string} [alt] - texto alternativo (default 'foto').
 * @param {string} [className] - clases CSS extra.
 * @param {number} [width] - ancho en px (default 110 — proporción carné).
 * @param {number} [height] - alto en px (default 140).
 * @param {object} [style] - estilos inline adicionales.
 */
export default function FotoImg({ fid, alt = 'foto', className = '', width = 110, height = 140, style }) {
  const [url, setUrl] = useState(null)

  useEffect(() => {
    let obj = null, dead = false
    // Descarga autenticada → blob → objectURL. Si el componente ya no está
    // montado cuando llega la respuesta, no setea estado (evita warning de
    // React y el objectURL queda huérfano → se revoca abajo igualmente).
    api.fotoContenido(fid).then((r) => r.blob()).then((b) => {
      obj = URL.createObjectURL(b)
      if (!dead) setUrl(obj)
    }).catch(() => {})
    // Cleanup: revoca el objectURL al cambiar de fid o desmontar.
    return () => { dead = true; if (obj) URL.revokeObjectURL(obj) }
  }, [fid])

  const dims = { width, height, objectFit: 'cover', ...style }
  // Placeholder con las mismas dimensiones mientras carga (o si falla).
  if (!url) return <div className={`foto-frame ${className}`} style={dims}>…</div>
  return <img src={url} alt={alt} className={className} style={dims} />
}
