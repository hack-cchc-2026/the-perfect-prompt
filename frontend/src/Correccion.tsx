import { useId, useState, type FormEvent } from 'react'
import { buscarPrecios, modoEjemplo } from './api'
import { cantidad, leerNumero, monto } from './formato'
import type { CambioTrabajo, ResultadoPrecioWeb, Trabajo } from './tipos'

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
  const cantInicial = t.cantidad_extra ? cantidad(t.cantidad_extra) : ''
  const [cant, setCant] = useState(cantInicial)
  const [precio, setPrecio] = useState(!t.partida && t.precio_unitario ? cantidad(t.precio_unitario) : '')
  const [error, setError] = useState<string | null>(null)
  const [consulta, setConsulta] = useState(t.descripcion)
  const [resultados, setResultados] = useState<ResultadoPrecioWeb[]>([])
  const [buscando, setBuscando] = useState(false)
  const [errorBusqueda, setErrorBusqueda] = useState<string | null>(null)

  const esNueva = origen === 'nueva'
  const unidad = t.unidad ?? 'unidad'
  // Sin cantidad escrita, el backend calcula con la de la solicitud. Solo se ofrece si aún
  // no hay una calculada: borrar una ya corregida no la devuelve a la original.
  const deLaPeticion =
    t.cantidad_extra === null && !t.faltantes.includes('cantidad') ? t.cantidad_pedida : null
  const usaLaPeticion = cant.trim() === '' && deLaPeticion !== null
  // El campo muestra dos decimales: si no se tocó, se envía el valor exacto.
  const sinTocar = cant !== '' && cant === cantInicial
  const nCantidad = usaLaPeticion ? deLaPeticion : sinTocar ? t.cantidad_extra : leerNumero(cant)
  const nPrecio = leerNumero(precio)
  const total = esNueva && nCantidad !== null && nPrecio !== null ? Math.round(nCantidad * nPrecio) : null

  async function buscar() {
    const texto = consulta.trim()
    if (texto.length < 2) {
      setErrorBusqueda('Escribe el nombre o la descripción del producto.')
      return
    }

    setBuscando(true)
    setErrorBusqueda(null)
    setResultados([])
    try {
      const encontrados = await buscarPrecios(texto)
      setResultados(encontrados)
      if (encontrados.length === 0) setErrorBusqueda('No encontramos resultados. Prueba con marca, modelo o unidad.')
    } catch (e) {
      setErrorBusqueda((e as Error).message)
    } finally {
      setBuscando(false)
    }
  }

  function enviar(e: FormEvent) {
    e.preventDefault()
    if (nCantidad === null) return setError('Escribe una cantidad mayor que cero, por ejemplo 36 o 12,5.')
    const escrita = usaLaPeticion ? {} : { cantidad: nCantidad }
    if (!esNueva) {
      if (!partida.trim()) return setError('Escribe el ítem del presupuesto del contrato, por ejemplo 3.11.1.')
      return onGuardar({
        decision: 'pendiente',
        ...escrita,
        ...((partida.trim() !== t.partida || t.clase === 'requiere_revision')
          ? { partida: partida.trim() }
          : {}),
      })
    }
    if (nPrecio === null || !Number.isInteger(nPrecio)) {
      return setError('Escribe el precio en pesos enteros, por ejemplo 175.000.')
    }
    onGuardar({
      decision: 'pendiente',
      ...escrita,
      ...((t.partida !== null || t.clase === 'requiere_revision') ? { partida: null } : {}),
      ...(t.partida !== null || nPrecio !== t.precio_unitario
        ? { precio_unitario: nPrecio }
        : {}),
    })
  }

  return (
    <form onSubmit={enviar} onChange={() => setError(null)} noValidate>
      <fieldset className="formulario" disabled={guardando}>
        <div className="ancho">
          <label htmlFor={`${id}-origen`}>De dónde sale el precio</label>
          <select id={`${id}-origen`} value={origen} onChange={(e) => setOrigen(e.target.value)}>
            <option value="nueva">Precio convenido, lo ingreso yo</option>
            <option value="contrato">Precio de un ítem del presupuesto del contrato</option>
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
              Si la dejas vacía, se calcula con la cantidad de la solicitud: {cantidad(deLaPeticion)}.
              Escríbela si la duda es sobre la cantidad.
            </p>
          )}
        </div>
        {esNueva ? (
          <>
            <div>
              <label htmlFor={`${id}-precio`}>Precio convenido por {unidad}</label>
              <input
                id={`${id}-precio`}
                inputMode="numeric"
                autoFocus={cant !== '' || deLaPeticion !== null}
                value={precio}
                aria-describedby={`${id}-ayuda-precio`}
                onChange={(e) => setPrecio(e.target.value)}
              />
              <p id={`${id}-ayuda-precio`} className="nota">
                Costo directo, sin gastos generales, utilidades ni IVA.
              </p>
            </div>
            <div className="ancho busqueda-precios">
              <label htmlFor={`${id}-busqueda`}>Buscar una referencia de precio en internet</label>
              <div className="busqueda-precios-control">
                <input
                  id={`${id}-busqueda`}
                  value={consulta}
                  onChange={(e) => {
                    setConsulta(e.target.value)
                    setResultados([])
                    setErrorBusqueda(null)
                  }}
                />
                <button
                  type="button"
                  disabled={modoEjemplo || buscando || consulta.trim().length < 2}
                  onClick={buscar}
                >
                  {buscando ? 'Buscando…' : 'Buscar referencias'}
                </button>
              </div>
              <p className="nota">
                Los resultados son referencias, no cotizaciones. Confirma moneda, unidad, IVA, despacho y vigencia.
                Aplicar un monto solo completa el campo; debes guardar los datos para usarlo.
              </p>
              {modoEjemplo && <p className="nota">Conecta el servidor para habilitar la búsqueda web.</p>}
              {errorBusqueda && <p className="error" role="alert">{errorBusqueda}</p>}
              {resultados.length > 0 && (
                <ul className="resultados-precios">
                  {resultados.map((resultado, indice) => (
                    <li key={`${resultado.url}-${indice}`}>
                      <a href={resultado.url} target="_blank" rel="noopener noreferrer">{resultado.titulo}</a>
                      {resultado.precio_mencionado && (
                        <p>
                          Precio mencionado: <strong>{resultado.precio_mencionado}</strong>
                          {resultado.moneda_detectada !== 'CLP' && ` (${resultado.moneda_detectada})`}
                        </p>
                      )}
                      {resultado.fragmento && <p className="nota">{resultado.fragmento}</p>}
                      {resultado.monto_detectado !== null && (
                        <button
                          type="button"
                          className="texto"
                          onClick={() => {
                            const montoDetectado = resultado.monto_detectado
                            if (montoDetectado !== null) setPrecio(cantidad(montoDetectado))
                          }}
                        >
                          {resultado.moneda_detectada === 'CLP'
                            ? 'Usar monto CLP'
                            : 'Usar monto; confirmar que sea CLP'}
                        </button>
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </>
        ) : (
          <div>
            <label htmlFor={`${id}-partida`}>Ítem del presupuesto del contrato</label>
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
          <output>{total !== null && `${monto(total)} de costo directo`}</output>
        </div>
        {error && <p className="error ancho" role="alert">{error}</p>}
      </fieldset>
    </form>
  )
}
