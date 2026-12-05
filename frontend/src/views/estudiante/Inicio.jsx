import { useCallback, useEffect, useState } from 'react'
import { api } from '../../api'
import CarneCard from '../../components/carne/CarneCard.jsx'
import { LoadingBlock } from '../../components/ui/Feedback.jsx'
import { ROL_LABEL } from '../../constants'

const FOTO_ESTADO_LABEL = {
  CONFIRMADA: 'Confirmada',
  CARGADA: 'En revisión',
}

function detalleDe(s, clave) {
  const items = s?.[clave]
  if (!items?.length) return ''
  return items.map((r) => `${r.concepto ?? 'Cargo'}${r.monto != null ? ` $${r.monto}` : ''}`).join(', ')
}

// Panel de solvencia (Colecturía + Biblioteca). Si un sistema externo no
// responde llega disponible=false y se ofrece reintento sin perder el dato.
function SolvenciaPanel({ solvencia, onReintentar }) {
  const filas = [
    { nombre: 'Colecturía', s: solvencia?.solvencia, detalleKey: 'rubros', queHacer: 'Regulariza tu pago en Colecturía para continuar con tus trámites.' },
    { nombre: 'Biblioteca', s: solvencia?.multas, detalleKey: 'multas', queHacer: 'Regulariza tus multas en Biblioteca para continuar con tus trámites.' },
  ]
  return (
    <section className="solvencia-panel" aria-label="Estado de solvencia">
      {filas.map((f) => {
        const s = f.s
        const na = !s || s.disponible === false
        const ok = !na && s.solvente
        const mal = !na && s.solvente === false
        return (
          <div key={f.nombre} className={`solvencia-item ${na ? 'is-na' : ok ? 'is-ok' : 'is-bad'}`}>
            <span className="solvencia-icon" aria-hidden="true">{na ? '—' : ok ? '✓' : '!'}</span>
            <div>
              <div className="solvencia-titulo">
                {f.nombre}: {na ? 'No disponible' : ok ? 'Solvente' : 'Con adeudo'}
              </div>
              <div className="solvencia-detalle">
                {na
                  ? 'No pudimos consultar el estado. '
                  : mal
                    ? `${detalleDe(s, f.detalleKey) || 'Adeudo pendiente'}. ${f.queHacer}`
                    : 'Sin adeudos pendientes.'}
              </div>
              {na && onReintentar && (
                <button type="button" className="solvencia-accion btn btn-outline-secondary btn-sm" onClick={onReintentar}>
                  Reintentar
                </button>
              )}
            </div>
          </div>
        )
      })}
    </section>
  )
}

export default function Inicio({ sesion, ir }) {
  const [exp, setExp] = useState(null)
  const [carne, setCarne] = useState(undefined)
  const [citas, setCitas] = useState([])
  const [fotos, setFotos] = useState(undefined)
  const [pendientes, setPendientes] = useState(null)
  const [solvencia, setSolvencia] = useState(undefined)
  const esStaff = ['ENCARGADO', 'ADMINISTRADOR'].includes(sesion.rol)
  const esAdmin = sesion.rol === 'ADMINISTRADOR'
  const tieneTitular = !!sesion.titular_id
  const cargarSolvencia = useCallback(() => {
    setSolvencia(undefined)
    api.miSolvencia().then(setSolvencia).catch(() => setSolvencia(null))
  }, [])
  useEffect(() => {
    if (tieneTitular) {
      api.miExpediente().then(setExp).catch(() => {})
      api.carneDeTitular(sesion.titular_id).then(setCarne).catch(() => setCarne(null))
      api.misCitas().then((d) => setCitas(d.items || [])).catch(() => {})
      api.fotos(sesion.titular_id).then((d) => setFotos(d.items || [])).catch(() => setFotos([]))
      cargarSolvencia()
    }
    if (esStaff) api.fotosPendientes().then((d) => setPendientes(d.items.length)).catch(() => setPendientes(0))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sesion])

  const proxima = citas.find((c) => c.estado === 'CONFIRMADA')
  const fotoActual = (fotos || []).find((f) => f.es_activa) || fotos?.[0]
  const nombre = exp?.nombre_completo?.split(' ')[0] || sesion.sub

  const ACCION_LABEL = {
    citas: 'Ir a citas', foto: 'Ir a mi foto', expediente: 'Ver expediente',
    'fotos-staff': 'Gestionar fotos',
  }
  const Tarjeta = ({ id, label, value, meta, accion }) => (
    <section className="summary-panel" aria-labelledby={id}>
      <div className="summary-label" id={id}>{label}</div>
      <div className="summary-value">{value}</div>
      <div className="summary-meta">{meta}</div>
      {accion && ir && (
        <button type="button" className="summary-action" onClick={() => ir(accion)}>
          {ACCION_LABEL[accion] || accion}
        </button>
      )}
    </section>
  )

  return (
    <div>
      <header className="mb-4">
        <h1 className="h3 mb-1">Hola, {nombre}</h1>
        <p className="text-muted mb-0">
          <span className={`rol-chip rol-${sesion.rol}`}>{ROL_LABEL[sesion.rol] || sesion.rol}</span>
          {exp && <> <span className="ms-2"><code>{exp.identificador}</code>, {exp.tipo}</span></>}
        </p>
      </header>

      {tieneTitular && (
        <section className="mb-4" aria-label="Tu carné institucional">
          {carne === undefined ? (
            <LoadingBlock label="Consultando tu carné" lines={2} />
          ) : carne ? (
            <CarneCard carne={carne} />
          ) : (
            <div className="paper p-4 text-center">
              <h2 className="h5 mb-1">Tu carné aún no está emitido</h2>
              <p className="text-muted small mb-2">
                Se genera en la unidad cuando tu fotografía esté confirmada.
              </p>
              {ir && <button type="button" className="summary-action" onClick={() => ir('foto')}>Ir a mi foto</button>}
            </div>
          )}
        </section>
      )}

      {tieneTitular && solvencia !== undefined && solvencia !== null && (
        <section className="mb-4" aria-label="Tu solvencia">
          <SolvenciaPanel solvencia={solvencia} onReintentar={cargarSolvencia} />
        </section>
      )}

      <div className="summary-grid">
        {tieneTitular && (<>
          <Tarjeta
            id="resumen-cita" label="Próxima cita"
            value={proxima ? <code>{proxima.comprobante}</code> : 'Ninguna'}
            meta={proxima ? `Franja ${proxima.franja_id}, ${proxima.estado}` : 'Reserva un horario en Citas'}
            accion="citas"
          />
          <Tarjeta
            id="resumen-foto" label="Fotografía"
            value={fotos === undefined ? 'Cargando' : fotoActual ? (FOTO_ESTADO_LABEL[fotoActual.estado] || fotoActual.estado) : 'Sin foto'}
            meta={fotoActual?.estado === 'CARGADA'
              ? 'Pendiente de confirmación presencial'
              : fotoActual?.estado === 'CONFIRMADA'
                ? 'Apta para el carné'
                : 'Sube una foto para iniciar tu carné'}
            accion="foto"
          />
          <Tarjeta
            id="resumen-academico" label="Datos académicos"
            value={exp?.datos_academicos?.calidad || 'Sin datos'}
            meta={exp?.datos_academicos?.cum != null ? `CUM ${exp.datos_academicos.cum}` : 'Sin datos académicos registrados'}
            accion="expediente"
          />
        </>)}
        {esStaff && (<>
          <Tarjeta
            id="resumen-fotos" label="Fotos por confirmar"
            value={pendientes === null ? 'Cargando' : pendientes}
            meta="Atención presencial pendiente"
            accion="fotos-staff"
          />
          <Tarjeta
            id="resumen-tramites" label="Trámites de staff"
            value="Carnés y cartas"
            meta="Disponibles desde las pestañas operativas"
          />
        </>)}
        {esAdmin && (
          <Tarjeta
            id="resumen-admin" label="Administración"
            value="Entorno y bitácora"
            meta="Configuración y auditoría del sistema"
          />
        )}
      </div>
    </div>
  )
}
