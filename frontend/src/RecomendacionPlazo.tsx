import { useRef, useState } from 'react'
import { cantidad, monto, porcentaje } from './formato'
import type { Analisis, CambioPlazo, Plazo, Recomendacion } from './tipos'

const TITULOS: Record<Recomendacion['estado'], string> = {
  faltan_datos: 'Faltan datos',
  no_conviene: 'No conviene',
  conviene_condiciones: 'Conviene con condiciones',
  conviene: 'Conviene',
}

type Campo = keyof Plazo

const CAMPOS: { campo: Campo; titulo: string }[] = [
  { campo: 'dias_agregados', titulo: 'Días que agregan los trabajos' },
  { campo: 'holgura', titulo: 'Holgura' },
  { campo: 'ampliacion', titulo: 'Ampliación de plazo que se pedirá' },
]

interface Props {
  analisis: Analisis
  bloqueado: boolean
  onCambiar: (cambio: CambioPlazo) => Promise<void>
}

export function RecomendacionPlazo({ analisis, bloqueado, onCambiar }: Props) {
  const [valores, setValores] = useState<Record<Campo, string>>({
    dias_agregados: analisis.plazo.dias_agregados?.toString() ?? '',
    holgura: analisis.plazo.holgura?.toString() ?? '',
    ampliacion: analisis.plazo.ampliacion?.toString() ?? '',
  })
  const [error, setError] = useState<string | null>(null)
  const cola = useRef<Promise<void>>(Promise.resolve())
  const recomendacion = analisis.recomendacion

  function cambiar(campo: Campo, texto: string) {
    setValores((actuales) => ({ ...actuales, [campo]: texto }))
    if (texto !== '' && !/^\d+$/.test(texto)) {
      setError('Ingresa días como un entero igual o mayor que cero.')
      return
    }
    setError(null)
    const valor = texto === '' ? null : Number(texto)
    const cambio: CambioPlazo = { [campo]: valor }
    const guardado = cola.current.catch(() => undefined).then(() => onCambiar(cambio))
    cola.current = guardado
    void guardado.catch((e) => setError((e as Error).message))
  }

  return (
    <section className="recomendacion" aria-labelledby="recomendacion-titulo">
      <h2 id="recomendacion-titulo">Recomendación según el plazo</h2>
      <p className="nota">
        La multa se calcula sobre el total neto del contrato. Las reglas son parámetros del caso; esta estimación orienta,
        pero la decisión final es de la persona.
      </p>
      {bloqueado && <p className="nota">El presupuesto está aprobado; los datos de plazo no se pueden cambiar.</p>}
      <div className="plazo-campos">
        {CAMPOS.map(({ campo, titulo }) => (
          <label key={campo}>
            {titulo}
            <input
              type="number"
              min="0"
              step="1"
              inputMode="numeric"
              value={valores[campo]}
              disabled={bloqueado}
              aria-invalid={Boolean(error)}
              onChange={(e) => cambiar(campo, e.currentTarget.value)}
            />
          </label>
        ))}
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      {recomendacion && (
        <div className={`recomendacion-resultado ${recomendacion.estado}`} aria-live="polite">
          <h3>{TITULOS[recomendacion.estado]}</h3>
          {recomendacion.faltantes.length > 0 && (
            <p>Falta completar: {recomendacion.faltantes.join(', ')}.</p>
          )}
          {recomendacion.motivos.map((motivo) => <p key={motivo}>{motivo}</p>)}
          <dl className="sustento">
            <div>
              <dt>Utilidad del presupuesto</dt>
              <dd>{recomendacion.utilidad.valor === null ? '—' : monto(recomendacion.utilidad.valor)}</dd>
              <small>{recomendacion.utilidad.origen}</small>
            </div>
            <div>
              <dt>Multa estimada</dt>
              <dd>{recomendacion.multa.valor === null ? '—' : monto(recomendacion.multa.valor)}</dd>
              <small>{recomendacion.multa.origen}</small>
            </div>
            <div>
              <dt>Resultado</dt>
              <dd>{recomendacion.resultado.valor === null ? '—' : monto(recomendacion.resultado.valor)}</dd>
              <small>{recomendacion.resultado.origen}</small>
            </div>
            <div>
              <dt>Porcentaje del presupuesto sobre el contrato</dt>
              <dd>
                {recomendacion.porcentaje_contrato.valor === null
                  ? '—'
                  : porcentaje(recomendacion.porcentaje_contrato.valor)}
              </dd>
              <small>{recomendacion.porcentaje_contrato.origen}</small>
            </div>
            <div>
              <dt>Tope de aumento</dt>
              <dd>
                {recomendacion.tope_aumento.valor === null
                  ? '—'
                  : porcentaje(recomendacion.tope_aumento.valor)}
              </dd>
              <small>{recomendacion.tope_aumento.origen}</small>
            </div>
            {recomendacion.dias_atraso !== null && (
              <div>
                <dt>Atraso estimado</dt>
                <dd>{cantidad(recomendacion.dias_atraso)} días</dd>
                <small>Días agregados − holgura − ampliación solicitada; mínimo 0.</small>
              </div>
            )}
          </dl>
        </div>
      )}
    </section>
  )
}
