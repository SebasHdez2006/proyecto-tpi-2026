// crypto.randomUUID solo existe en contexto seguro (https/localhost);
// en previews http o navegadores viejos hay que usar un fallback.
export const nuevaIdemKey = () =>
  globalThis.crypto?.randomUUID?.()
  ?? `${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}${Math.random().toString(36).slice(2)}`
