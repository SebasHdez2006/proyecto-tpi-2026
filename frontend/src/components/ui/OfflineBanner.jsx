/**
 * OfflineBanner — aviso honesto de "sin conexión" (plan §8.2).
 *
 * La PWA sirve el shell y lecturas recientes desde caché (workbox), pero
 * las escrituras fallarán con ERR_SIN_CONEXION al intentar llegar a la API.
 * Este banner:
 * - Se muestra mientras navigator.onLine sea false (o tras evento 'offline').
 * - Al volver la conexión ('online') se oculta y llama onReconnect para que
 *   App.jsx remonte la vista actual y revalide sus datos contra la red.
 *
 * role="alert" para que los lectores de pantalla lo anuncien de inmediato.
 */
import { useEffect, useState } from 'react'
import { TEXTOS } from '../../i18n/textos'

/**
 * @param {() => void} [onReconnect] - callback al recuperar la conexión
 *   (App.jsx lo usa para incrementar `refresco` y remontar la vista).
 */
export default function OfflineBanner({ onReconnect }) {
  // Estado inicial: navigator.onLine puede ser false ya al montar
  // (si el usuario cargó la app estando offline, desde la caché del SW).
  const [offline, setOffline] = useState(() => typeof navigator !== 'undefined' && !navigator.onLine)
  useEffect(() => {
    const off = () => setOffline(true)
    const on = () => { setOffline(false); onReconnect?.() }
    window.addEventListener('offline', off)
    window.addEventListener('online', on)
    return () => {
      window.removeEventListener('offline', off)
      window.removeEventListener('online', on)
    }
  }, [onReconnect])
  if (!offline) return null
  return (
    <div className="offline-banner" role="alert">
      <strong>{TEXTOS.offline.titulo}.</strong> {TEXTOS.offline.detalle}
    </div>
  )
}
