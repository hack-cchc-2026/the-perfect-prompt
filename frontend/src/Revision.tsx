import { modoEjemplo, urlSolicitud } from './api'
import { monto, porcentaje } from './formato'
import { Icono } from './Icono'
import { TrabajoFila } from './TrabajoFila'
import type { Analisis, CambioTrabajo } from './tipos'

interface Props {
  analisis: Analisis
  contrato: string
  peticion: string
  onCambiar: (trabajoId: string, cambio: CambioTrabajo) => Promise<void>
  onVolver: () => void
}

export function Revision({ analisis, contrato, peticion, onCambiar, onVolver }: Props) {
  const { trabajos } = analisis
  const hayAprobados = trabajos.some((t) => t.decision === 'aprobada')
  const faltan = trabajos.filter((t) => t.decision === 'pendiente' && t.clase !== 'ya_cubierto').length
  const puedeDescargar = hayAprobados && !modoEjemplo

  return (
    <>
      <header className="cabecera">
        <div>
          <h1>Revisa cada trabajo pedido</h1>
          <p>{contrato}, contrato por {monto(analisis.total_contrato ?? 0)} netos</p>
        </div>
        <div className="acciones">
          <button type="button" className="sobre-color" onClick={onVolver}>Cambiar documentos</button>
          {puedeDescargar ? (
            <a className="boton principal" href={urlSolicitud(analisis.id)} download>
              <Icono tipo="descargar" /> Descargar solicitud
            </a>
          ) : (
            <button type="button" className="principal" disabled><Icono tipo="descargar" /> Descargar solicitud</button>
          )}
          {!puedeDescargar && (
            <p>{hayAprobados ? 'Requiere el servidor conectado.' : 'Aprueba al menos un trabajo.'}</p>
          )}
        </div>
      </header>

      <main>
        <details className="peticion">
          <summary>Ver la petición completa</summary>
          <pre>{peticion}</pre>
        </details>

        {trabajos.length === 0 ? (
          <p>No encontramos trabajos en la petición. Revisa que hayas pegado el mensaje completo.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th scope="col">Trabajo pedido</th>
                <th scope="col">Resultado</th>
                <th scope="col" className="num">Adicional</th>
                <th scope="col" className="num">Precio neto</th>
                <th scope="col" className="num">Monto neto</th>
                <th scope="col">Decisión</th>
              </tr>
            </thead>
            <tbody>
              {trabajos.map((t) => (
                <TrabajoFila key={t.id} trabajo={t} onCambiar={(cambio) => onCambiar(t.id, cambio)} />
              ))}
            </tbody>
            <tfoot aria-live="polite">
              <tr>
                <th scope="row" colSpan={4}>
                  Adicionales aprobados
                  <span>
                    {faltan === 0
                      ? 'No quedan trabajos por decidir'
                      : faltan === 1
                        ? 'Falta 1 trabajo por decidir'
                        : `Faltan ${faltan} trabajos por decidir`}
                  </span>
                </th>
                <td className="num total">{monto(analisis.total_adicionales ?? 0)}</td>
                <td>{porcentaje(analisis.porcentaje ?? 0)} del contrato</td>
              </tr>
            </tfoot>
          </table>
        )}
      </main>
    </>
  )
}
