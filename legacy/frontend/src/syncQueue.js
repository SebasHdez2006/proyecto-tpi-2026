// syncQueue.js — Cola offline en IndexedDB de la PoC — LEGACY, ya no se usa.
//
// Implementaba una cola de mutaciones offline: enqueue() guardaba
// {path, method, body} en IndexedDB ('tpi115-offline'/'sync-queue') y
// flush() las reenviaba al API cuando volvía la conexión.
//
// Por qué es obsoleto (contrato §3.5.4 del documento de diseño):
//   Las operaciones del sistema están clasificadas como NetworkOnly —
//   NO hay soporte offline ni datos locales; si no hay red, la app
//   muestra error y el usuario reintenta. Una cola de escrituras
//   diferidas rompería la atomicidad de cupos (RN-15) y la idempotencia
//   de emisiones (idempotency_key), además de complicar la revocación de
//   sesiones. La App.jsx actual no importa este módulo.
//
// Se conserva en legacy/ solo como referencia del enfoque original.

const DB_NAME = 'tpi115-offline'
const STORE = 'sync-queue'

/**
 * Abre (o crea) la base IndexedDB 'tpi115-offline' v1 con el object store
 * 'sync-queue' (keyPath 'id' autoincremental). Devuelve una Promise<IDBDatabase>.
 */
function openDb() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, 1)
    req.onupgradeneeded = () =>
      req.result.createObjectStore(STORE, { keyPath: 'id', autoIncrement: true })
    req.onsuccess = () => resolve(req.result)
    req.onerror = () => reject(req.error)
  })
}

/**
 * Encola una mutación {path, method, body} para enviarla luego con flush().
 * `queuedAt` registra el timestamp de encolado (Date.now()).
 */
export async function enqueue(path, method, body) {
  const db = await openDb()
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE, 'readwrite')
    tx.objectStore(STORE).add({ path, method, body, queuedAt: Date.now() })
    tx.oncomplete = () => resolve()
    tx.onerror = () => reject(tx.error)
  })
}

/** Devuelve cuántas mutaciones hay pendientes en la cola. */
export async function pendingCount() {
  const db = await openDb()
  return new Promise((resolve, reject) => {
    const req = db.transaction(STORE, 'readonly').objectStore(STORE).count()
    req.onsuccess = () => resolve(req.result)
    req.onerror = () => reject(req.error)
  })
}

/**
 * Reenvía las mutaciones encoladas al API (en orden de encolado).
 * - Por cada item: fetch a apiBase+path con credentials:'include';
 *   si res.ok se borra de la cola; si no, se marca fallida y se sigue.
 * - Si el fetch lanza (sin red), marca el item offline y hace break:
 *   las siguientes también fallarían, no tiene sentido seguir.
 * - Devuelve [{id, ok, status?|offline?}] por item procesado.
 */
export async function flush(apiBase = '/api') {
  const db = await openDb()
  const items = await new Promise((resolve, reject) => {
    const req = db.transaction(STORE, 'readonly').objectStore(STORE).getAll()
    req.onsuccess = () => resolve(req.result)
    req.onerror = () => reject(req.error)
  })
  const results = []
  for (const item of items) {
    try {
      const res = await fetch(`${apiBase}${item.path}`, {
        method: item.method,
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: item.body !== undefined ? JSON.stringify(item.body) : undefined,
      })
      if (!res.ok) {
        results.push({ id: item.id, ok: false, status: res.status })
        continue
      }
      // Éxito: borrar el item de la cola (otra transacción).
      await new Promise((resolve, reject) => {
        const tx = db.transaction(STORE, 'readwrite')
        tx.objectStore(STORE).delete(item.id)
        tx.oncomplete = () => resolve()
        tx.onerror = () => reject(tx.error)
      })
      results.push({ id: item.id, ok: true })
    } catch {
      results.push({ id: item.id, ok: false, offline: true })
      break
    }
  }
  return results
}
