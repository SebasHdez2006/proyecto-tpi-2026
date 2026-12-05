// Hoja de la carta de egresado: papel blanco con serif, usada en la vista
// del estudiante y como vista previa en la emisión del staff.
export default function CartaHoja({ nombre, identificador, calidad, cum, numero, fechaEmision, mini }) {
  return (
    <article className={`carta-hoja ${mini ? 'carta-hoja-mini' : ''}`}>
      <header className="carta-hoja-head">
        <div className="carta-hoja-marca">Universidad Experimental</div>
        <div className="carta-hoja-unidad">Unidad de Carné Institucional</div>
      </header>
      <h3 className="carta-hoja-titulo">Carta de egresado</h3>
      <p className="carta-hoja-numero">N.º <strong>{numero || '—'}</strong></p>
      <div className="carta-hoja-cuerpo">
        <p>
          La Unidad de Carné Institucional hace constar que{' '}
          <strong>{nombre || 'el titular'}</strong>
          {identificador ? <> (identificador <code>{identificador}</code>)</> : null}{' '}
          ha completado su carrera con calidad académica{' '}
          <strong>{calidad || '—'}</strong>
          {cum != null ? <> y un índice académico acumulado (CUM) de <strong>{cum}</strong></> : null}.
        </p>
        <p>
          En fe de lo cual se expide la presente carta de egresado, válida como
          respaldo del trámite correspondiente.
        </p>
      </div>
      <footer className="carta-hoja-pie">
        <div className="carta-hoja-fecha">
          Emitida el {fechaEmision ? new Date(fechaEmision).toLocaleDateString('es-SV', { day: 'numeric', month: 'long', year: 'numeric' }) : '—'}
        </div>
        <div className="carta-hoja-firma">
          <div className="carta-hoja-firma-linea" />
          <div>Dirección de la unidad</div>
        </div>
      </footer>
    </article>
  )
}
