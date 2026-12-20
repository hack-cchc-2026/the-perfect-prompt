import { cantidad, monto, porcentaje } from './formato'
import type { Analisis } from './tipos'

const conTasa = (nombre: string, tasa: number | null) => (tasa === null ? nombre : `${nombre} (${cantidad(tasa)} %)`)

export function Presupuesto({ analisis: a }: { analisis: Analisis }) {
  return (
    <section className="tarjeta" aria-labelledby="presupuesto-titulo">
      <h2 id="presupuesto-titulo">Presupuesto</h2>
      <p className="cifra">
        {monto(a.total_adicionales ?? 0)}
        <small>
          Total neto{a.porcentaje !== null && `, ${porcentaje(a.porcentaje)} del presupuesto del contrato`}
        </small>
      </p>
      <dl className="totales">
        <div><dt>Costo directo</dt><dd>{monto(a.costo_directo ?? 0)}</dd></div>
        <div><dt>{conTasa('Gastos generales', a.gastos_generales_porcentaje)}</dt><dd>{monto(a.gastos_generales ?? 0)}</dd></div>
        <div><dt>{conTasa('Utilidades', a.utilidades_porcentaje)}</dt><dd>{monto(a.utilidades ?? 0)}</dd></div>
        <div><dt>IVA (19 %)</dt><dd>{monto(a.iva ?? 0)}</dd></div>
        <div className="fuerte"><dt>Total con IVA</dt><dd>{monto(a.total ?? 0)}</dd></div>
      </dl>
    </section>
  )
}
