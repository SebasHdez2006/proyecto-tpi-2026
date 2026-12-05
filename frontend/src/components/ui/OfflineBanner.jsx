import { useEffect, useState } from 'react'
import { TEXTOS } from '../../i18n/textos'

// Banner honesto de offline (plan §8.2): la PWA sirve el shell y lecturas
// recientes desde caché; las escrituras fallarán con ERR_SIN_CONEXION.
// Al volver la conexión se avisa a la app para revalidar la vista actual.
export default function OfflineBanner({ onReconnect }) {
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
