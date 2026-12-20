import { useRef, useState } from 'react'
import { cantidad, monto, porcentaje } from './formato'
import type { Analisis, Bases, CambioPlazo, NombreRegla, Plazo, Recomendacion, SugerenciaPlazo } from './tipos'

const TITULOS: Record<Recomendacion['estado'], string> = {
  faltan_datos: 'Faltan datos',
  no_conviene: 'No conviene',
  conviene_condiciones: 'Conviene con condiciones',
  conviene: 'Conviene',
}

const REGLAS: Record<NombreRegla, string> = {
  dias_tramo_inicial: 'Primer tramo de la multa por atraso',
  tasa_tramo_inicial_por_mil: 'Multa diaria en el primer tramo',
  tasa_desde_sexto_porcentaje: 'Multa diaria después del primer tramo',
  tope_porcentaje: 'Tope de las multas',
  tope_aumento_porcentaje: 'Tope de aumento del contrato',
  garantia_porcentaje: 'Garantía de fiel cumplimiento',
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
  const { sugerencia } = analisis
  const propuesta = valoresPropuestos(sugerencia)
  // Los campos solo se muestran al ajustar, o si la persona ya guardó valores distintos de la propuesta.
  const [ajustando, setAjustando] = useState(() => hayValoresPropios(analisis.plazo, propuesta))
  const aceptada = propuesta !== null && CAMPOS.every(({ campo }) => analisis.plazo[campo] === propuesta[campo])
  const cola = useRef<Promise<void>>(Promise.resolve())
  const { recomendacion, ejecucion } = analisis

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

  function aceptar() {
    if (!propuesta) return
    setError(null)
    setValores({
      dias_agregados: String(propuesta.dias_agregados),
      holgura: String(propuesta.holgura),
      ampliacion: String(propuesta.ampliacion),
    })
    const guardado = cola.current.catch(() => undefined).then(() => onCambiar(propuesta))
    cola.current = guardado
    void guardado.catch((e) => setError((e as Error).message))
  }

  return (
    <section className="tarjeta recomendacion" aria-labelledby="recomendacion-titulo">
      <h2 id="recomendacion-titulo">Recomendación según el plazo</h2>
      <p className="nota">
        La multa se calcula sobre el total neto del contrato. El sustento indica de dónde sale cada regla; esta estimación
        orienta, pero la decisión final es de la persona.
      </p>
      {bloqueado && <p className="nota">El presupuesto está aprobado; los datos de plazo no se pueden cambiar.</p>}
      {sugerencia && !bloqueado && (
        <PropuestaPlazo
          sugerencia={sugerencia}
          aceptada={aceptada}
          guardado={analisis.plazo}
          ajustando={ajustando}
          onAceptar={aceptar}
          onAjustar={() => setAjustando((valor) => !valor)}
        />
      )}
      {(ajustando || !sugerencia || bloqueado) && (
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
      )}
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
          {ejecucion && (
            <dl className="sustento">
              <div>
                <dt>Trabajo propio</dt>
                <dd>{porcentaje(ejecucion.propio_porcentaje)}</dd>
                <small>Del costo directo de los trabajos aprobados.</small>
              </div>
              <div>
                <dt>Trabajo subcontratado</dt>
                <dd>{porcentaje(ejecucion.subcontratado_porcentaje)}</dd>
                <small>Del costo directo de los trabajos aprobados. No cambia la recomendación.</small>
              </div>
            </dl>
          )}
          {ejecucion?.aviso && <p className="aviso-subcontratado">{ejecucion.aviso}</p>}
        </div>
      )}
    </section>
  )
}

type Propuesta = Record<Campo, number>

/** Nula si faltan días que proponer: sin ellos no hay nada que aceptar. */
function valoresPropuestos(sugerencia: SugerenciaPlazo | null): Propuesta | null {
  if (!sugerencia) return null
  const { dias_agregados: dias, holgura, ampliacion } = sugerencia
  if (dias.valor === null || holgura.valor === null || ampliacion.valor === null) return null
  return { dias_agregados: dias.valor, holgura: holgura.valor, ampliacion: ampliacion.valor }
}

function hayValoresPropios(plazo: Plazo, propuesta: Propuesta | null): boolean {
  return CAMPOS.some(({ campo }) => plazo[campo] !== null && plazo[campo] !== propuesta?.[campo])
}

interface PropuestaProps {
  sugerencia: SugerenciaPlazo
  aceptada: boolean
  guardado: Plazo
  ajustando: boolean
  onAceptar: () => void
  onAjustar: () => void
}

function PropuestaPlazo({ sugerencia, aceptada, guardado, ajustando, onAceptar, onAjustar }: PropuestaProps) {
  const { dias_agregados: dias, holgura, ampliacion, detalle, no_estimados: noEstimados } = sugerencia
  const puedeAceptar = dias.valor !== null
  return (
    <div className="propuesta-plazo">
      <h3>Propuesta del agente</h3>
      {puedeAceptar ? (
        <dl className="sustento">
          <div>
            <dt>Días que agregan los trabajos</dt>
            <dd>{cantidad(dias.valor as number)} días</dd>
            <small>{dias.origen}</small>
          </div>
          <div>
            <dt>Holgura</dt>
            <dd>{cantidad(holgura.valor as number)} días</dd>
            <small>{holgura.origen}</small>
          </div>
          <div>
            <dt>Ampliación de plazo que se pedirá</dt>
            <dd>{cantidad(ampliacion.valor as number)} días</dd>
            <small>{ampliacion.origen}</small>
          </div>
        </dl>
      ) : (
        <p className="nota">{dias.origen}</p>
      )}
      {detalle.length > 0 && (
        <details>
          <summary>Cómo se estimaron los días</summary>
          <ul className="nota">
            {detalle.map((d) => (
              <li key={d.id}>{d.descripcion}: {d.calculo} = {cantidad(Math.round(d.dias * 10) / 10)} días</li>
            ))}
          </ul>
        </details>
      )}
      {noEstimados.length > 0 && (
        <p className="nota">No se contaron: {noEstimados.join(' ')}</p>
      )}
      {!aceptada && CAMPOS.some(({ campo }) => guardado[campo] !== null) && (
        <p className="nota">
          La recomendación usa los valores guardados ({CAMPOS.map(({ campo }) => guardado[campo] ?? '—').join(' · ')}
          {' '}días agregados · holgura · ampliación), que difieren de esta propuesta.
        </p>
      )}
      <div className="propuesta-acciones">
        <button type="button" className="principal" disabled={!puedeAceptar || aceptada} onClick={onAceptar}>
          {aceptada ? 'Propuesta aceptada' : 'Aceptar propuesta'}
        </button>
        <button type="button" aria-expanded={ajustando} onClick={onAjustar}>
          {ajustando ? 'Ocultar campos' : 'Ajustar'}
        </button>
      </div>
    </div>
  )
}

export function ReglasBases({ bases }: { bases: Bases }) {
  return (
    <section className="tarjeta">
      <h2>Reglas leídas de las bases</h2>
      {bases.error ? (
        <p className="error">No se pudieron leer las bases. {bases.error}</p>
      ) : (
        <dl className="sustento">
          {bases.reglas.map((r) => (
            <div key={r.nombre}>
              <dt>{REGLAS[r.nombre]}</dt>
              <dd>{r.valor === null ? 'No encontrada' : `${cantidad(r.valor)} ${r.unidad}`}</dd>
              <small>
                {r.cita ? `Bases, página ${r.cita.pagina}: “${r.cita.fragmento}”` : r.detalle}
              </small>
            </div>
          ))}
        </dl>
      )}
    </section>
  )
}
