import { useId, useState, type FormEvent } from 'react'
import { cantidad, leerNumero, monto } from './formato'
import type { CambioTrabajo, Trabajo } from './tipos'

interface Props {
  trabajo: Trabajo
  guardando: boolean
  onGuardar: (cambio: CambioTrabajo) => void
  onCancelar: () => void
}

export function Correccion({ trabajo: t, guardando, onGuardar, onCancelar }: Props) {
  const id = useId()
  const [origen, setOrigen] = useState(t.partida ? 'contrato' : 'nueva')
  const [partida, setPartida] = useState(t.partida ?? '')
  const [cant, setCant] = useState(t.cantidad_extra ? cantidad(t.cantidad_extra) : '')
  const [precio, setPrecio] = useState(!t.partida && t.precio_unitario ? cantidad(t.precio_unitario) : '')
  const [error, setError] = useState<string | null>(null)

  const esNueva = origen === 'nueva'
  const unidad = t.unidad ?? 'unidad'
  // Sin cantidad escrita, el backend calcula con la de la petición. Solo se ofrece si aún
  // no hay una calculada: borrar una ya corregida no la devuelve a la original.
  const deLaPeticion =
    t.cantidad_extra === null && !t.faltantes.includes('cantidad') ? t.cantidad_pedida : null
  const usaLaPeticion = cant.trim() === '' && deLaPeticion !== null
  const nCantidad = usaLaPeticion ? deLaPeticion : leerNumero(cant)
  const nPrecio = leerNumero(precio)
  const total = esNueva && nCantidad !== null && nPrecio !== null ? Math.round(nCantidad * nPrecio) : null

  function enviar(e: FormEvent) {
    e.preventDefault()
    if (nCantidad === null) return setError('Escribe una cantidad mayor que cero, por ejemplo 36 o 12,5.')
    const escrita = usaLaPeticion ? {} : { cantidad: nCantidad }
    if (!esNueva) {
      if (!partida.trim()) return setError('Escribe el ítem del contrato, por ejemplo 3.12.2.2.')
      return onGuardar({ decision: 'pendiente', partida: partida.trim(), ...escrita })
    }
    if (nPrecio === null || !Number.isInteger(nPrecio)) {
      return setError('Escribe el precio en pesos enteros, por ejemplo 14.000.')
    }
    onGuardar({ decision: 'pendiente', partida: null, ...escrita, precio_unitario: nPrecio })
  }

  return (
    <form onSubmit={enviar} onChange={() => setError(null)} noValidate>
      <fieldset className="formulario" disabled={guardando}>
        <div className="ancho">
          <label htmlFor={`${id}-origen`}>De dónde sale el precio</label>
          <select id={`${id}-origen`} value={origen} onChange={(e) => setOrigen(e.target.value)}>
            <option value="nueva">Partida nueva, yo pongo el precio</option>
            <option value="contrato">Precio de un ítem del contrato</option>
          </select>
        </div>
        <div>
          <label htmlFor={`${id}-cantidad`}>Cantidad adicional ({unidad})</label>
          <input
            id={`${id}-cantidad`}
            inputMode="decimal"
            autoFocus={cant === '' && deLaPeticion === null}
            aria-describedby={deLaPeticion !== null ? `${id}-ayuda` : undefined}
            value={cant}
            onChange={(e) => setCant(e.target.value)}
          />
          {deLaPeticion !== null && (
            <p id={`${id}-ayuda`} className="nota">
              Si la dejas vacía, se calcula con la cantidad de la petición: {cantidad(deLaPeticion)}.
            </p>
          )}
        </div>
        {esNueva ? (
          <div>
            <label htmlFor={`${id}-precio`}>Precio neto por {unidad}</label>
            <input
              id={`${id}-precio`}
              inputMode="numeric"
              autoFocus={cant !== '' || deLaPeticion !== null}
              value={precio}
              onChange={(e) => setPrecio(e.target.value)}
            />
          </div>
        ) : (
          <div>
            <label htmlFor={`${id}-partida`}>Ítem del contrato</label>
            <input
              id={`${id}-partida`}
              autoFocus={deLaPeticion !== null}
              value={partida}
              onChange={(e) => setPartida(e.target.value)}
            />
          </div>
        )}
        <div className="cierre ancho">
          <button className="principal" type="submit">{guardando ? 'Guardando…' : 'Guardar datos'}</button>
          <button type="button" onClick={onCancelar}>Cancelar</button>
          <output>{total !== null && `${monto(total)} netos`}</output>
        </div>
        {error && <p className="error ancho" role="alert">{error}</p>}
      </fieldset>
    </form>
  )
}
