// hooks.js — Hooks React de la PoC (Fase 0) — LEGACY, ya no se usan.
//
// Dos utilidades del demo inicial:
//   - useOnline:        estado navigator.onLine reactivo (eventos
//                       online/offline del navegador).
//   - useInstallPrompt: captura el evento beforeinstallprompt del navegador
//                       para poder disparar la instalación de la PWA a mano.
//
// Por qué son obsoletos: la App.jsx actual (frontend/src/App.jsx) no los
// importa — el rediseño UI/UX eliminó el banner de instalación y el
// indicador de conectividad del demo. vite-plugin-pwa ya gestiona el SW
// de forma declarativa. Se conservan en legacy/ solo como referencia.
import { useEffect, useState } from 'react'

/**
 * Devuelve true/false según navigator.onLine, suscrito a los eventos
 * 'online'/'offline' de window. Limpia los listeners al desmontar.
 */
export function useOnline() {
  const [online, setOnline] = useState(navigator.onLine)
  useEffect(() => {
    const on = () => setOnline(true)
    const off = () => setOnline(false)
    window.addEventListener('online', on)
    window.addEventListener('offline', off)
    return () => {
      window.removeEventListener('online', on)
      window.removeEventListener('offline', off)
    }
  }, [])
  return online
}

/**
 * Captura el BeforeInstallPromptEvent del navegador (si el PWA es
 * instalable) y lo devuelve para que la UI pueda llamar a prompt() cuando
 * el usuario quiera instalar. null si el navegador no lo disparó.
 */
export function useInstallPrompt() {
  const [prompt, setPrompt] = useState(null)
  useEffect(() => {
    const handler = (e) => {
      e.preventDefault()   // evita el mini-infobar automático del navegador
      setPrompt(e)
    }
    window.addEventListener('beforeinstallprompt', handler)
    return () => window.removeEventListener('beforeinstallprompt', handler)
  }, [])
  return prompt
}
