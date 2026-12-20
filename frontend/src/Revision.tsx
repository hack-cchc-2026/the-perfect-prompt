import { monto, porcentaje } from './formato'
import { TrabajoFila } from './TrabajoFila'
import type { Analisis, CambioTrabajo, Documentos } from './tipos'

interface Props {
  analisis: Analisis
  /** Nulo si el análisis se retomó desde la URL. */
  documentos: Documentos | null
  onCambiar: (trabajoId: string, cambio: CambioTrabajo) => Promise<void>
}

export function Revision({ analisis, documentos: d, onCambiar }: Props) {
  const { trabajos } = analisis
  const bloqueado = analisis.anexo?.estado === 'aprobado'
  const preliminar = analisis.presupuesto_preliminar
  const sinMonto = trabajos.filter(
    (t) => t.decision !== 'descartada'
      && t.clase !== 'ya_cubierto'
      && (t.monto === null || t.monto <= 0 || t.clase === 'requiere_revision'),
  ).length
  const faltan = trabajos.filter(
    (t) => t.decision === 'pendiente' && t.clase !== 'ya_cubierto'
  ).length

  return (
    <section className="tarjeta" aria-labelledby="trabajos-titulo">
      <div className="tarjeta-cabeza">
        <div>
          <h2 id="trabajos-titulo">Trabajos de la solicitud</h2>
          <p className="nota">
            {d?.formaPeticion === 'pdf' && d.peticionArchivo ? `${d.peticionArchivo.name}. ` : ''}
            Abre un trabajo para ver de qué documento y página salió.
          </p>
        </div>
        <p className="actores">
          <span className="actor agente">Propone el agente</span>
          <span className="actor persona">Decides tú</span>
        </p>
      </div>
      {bloqueado && (
        <p className="nota">El presupuesto está aprobado. Para cambiar un trabajo, vuélvelo a pendiente en Respuesta.</p>
      )}
      {d?.formaPeticion === 'texto' && (
        <details className="peticion">
          <summary>Ver la solicitud completa</summary>
          <pre>{d.peticionTexto}</pre>
        </details>
      )}

        {trabajos.length === 0 ? (
          <p>No encontramos trabajos en la solicitud. Revisa que esté completa.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th scope="col">Trabajo pedido</th>
                <th scope="col">Resultado</th>
                <th scope="col" className="num">Cantidad</th>
                <th scope="col" className="num">Precio unitario</th>
                <th scope="col" className="num">Costo directo</th>
                <th scope="col">Decisión</th>
              </tr>
            </thead>
            <tbody>
              {trabajos.map((t) => (
                <TrabajoFila
                  key={t.id}
                  trabajo={t} bloqueado={bloqueado}
                  cotizacion={analisis.cotizaciones?.[t.id]}
                  onCambiar={(cambio) => onCambiar(t.id, cambio)}
                />
              ))}
            </tbody>
            <tfoot aria-live="polite">
              {preliminar && (
                <>
                  <tr className="neto">
                    <th scope="row" colSpan={4}>
                      Presupuesto preliminar neto
                      <span>Incluye trabajos pendientes calculables y aprobados</span>
                    </th>
                    <td className="num total">
                      {monto(preliminar.total_adicionales)}
                    </td>
                    <td>{porcentaje(preliminar.porcentaje)} del contrato</td>
                  </tr>
                  <tr>
                    <th scope="row" colSpan={4}>
                      Presupuesto preliminar con IVA
                      <span>
                        {sinMonto > 0
                          ? `Estimación parcial: ${sinMonto} trabajo(s) sin monto validado`
                          : 'Estimación sujeta a aprobación humana'}
                      </span>
                    </th>
                    <td className="num monto">{monto(preliminar.total)}</td>
                    <td />
                  </tr>
                </>
              )}
              <tr>
                <th scope="row" colSpan={4}>
                  Costo directo de lo aprobado
                  <span>
                    {faltan === 0
                      ? 'No quedan trabajos por decidir'
                      : faltan === 1
                        ? 'Falta 1 trabajo por decidir'
                        : `Faltan ${faltan} trabajos por decidir`}
                  </span>
                </th>
                <td className="num">{monto(analisis.costo_directo ?? 0)}</td>
                <td />
              </tr>
              <tr>
                <th scope="row" colSpan={4}>Gastos generales ({analisis.gastos_generales_porcentaje !== null ? porcentaje(analisis.gastos_generales_porcentaje) : 'Sin dato'})</th>
                <td className="num">{monto(analisis.gastos_generales ?? 0)}</td>
                <td />
              </tr>
              <tr>
                <th scope="row" colSpan={4}>Utilidades ({analisis.utilidades_porcentaje !== null ? porcentaje(analisis.utilidades_porcentaje) : 'Sin dato'})</th>
                <td className="num">{monto(analisis.utilidades ?? 0)}</td>
                <td />
              </tr>
              <tr className="neto">
                <th scope="row" colSpan={4}>Total neto aprobado</th>
                <td className="num total">{monto(analisis.total_adicionales ?? 0)}</td>
                <td>{analisis.porcentaje !== null && `${porcentaje(analisis.porcentaje)} del contrato`}</td>
              </tr>
              <tr>
                <th scope="row" colSpan={4}>IVA (19 %)</th>
                <td className="num">{monto(analisis.iva ?? 0)}</td>
                <td />
              </tr>
              <tr>
                <th scope="row" colSpan={4}>Total aprobado con IVA</th>
                <td className="num monto">{monto(analisis.total ?? 0)}</td>
                <td />
              </tr>
            </tfoot>
          </table>
        )}
    </section>
  )
}
