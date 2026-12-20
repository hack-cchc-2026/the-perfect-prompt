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
  // Con un texto a medias ("-") el navegador entrega un valor vacío; sin esto se tomaría por un campo en blanco.
  const [ilegibles, setIlegibles] = useState<Partial<Record<Campo, boolean>>>({})
  const [errorGuardado, setErrorGuardado] = useState<string | null>(null)
  const { sugerencia } = analisis
  const propuesta = valoresPropuestos(sugerencia)
  // Los campos solo se muestran al ajustar, o si la persona ya guardó valores distintos de la propuesta.
  const [ajustando, setAjustando] = useState(() => hayValoresPropios(analisis.plazo, propuesta))
  // Aprobado el presupuesto, se muestra lo guardado: lo que quedó a medio escribir ya no se puede corregir.
  const invalidos = bloqueado ? [] : CAMPOS.filter(({ campo }) => ilegibles[campo] || !esValido(valores[campo]))
  const errorVisible = bloqueado ? null : errorGuardado
  const coincide = propuesta !== null && CAMPOS.every(({ campo }) => analisis.plazo[campo] === propuesta[campo])
  // Si lo escrito no es válido o no se guardó, se puede volver a aceptar la propuesta para recuperarla.
  const aceptada = coincide && invalidos.length === 0 && !errorVisible
  const cola = useRef<Promise<void>>(Promise.resolve())
  // Lo que falló al guardar se reenvía con el cambio siguiente, para que el resultado calce con todos los campos.
  const sinGuardar = useRef<CambioPlazo>({})
  const { recomendacion, ejecucion } = analisis

  function guardar(cambio: CambioPlazo) {
    cola.current = cola.current.then(async () => {
      const pendiente = { ...sinGuardar.current, ...cambio }
      try {
        await onCambiar(pendiente)
        sinGuardar.current = {}
        setErrorGuardado(null)
      } catch (e) {
        sinGuardar.current = pendiente
        setErrorGuardado((e as Error).message)
      }
    })
  }

  function cambiar(campo: Campo, texto: string, ilegible: boolean) {
    setValores((actuales) => ({ ...actuales, [campo]: texto }))
    setIlegibles((actuales) => ({ ...actuales, [campo]: ilegible }))
    if (ilegible || !esValido(texto)) return
    guardar({ [campo]: texto === '' ? null : Number(texto) })
  }

  function aceptar() {
    if (!propuesta) return
    setIlegibles({})
    setValores({
      dias_agregados: String(propuesta.dias_agregados),
      holgura: String(propuesta.holgura),
      ampliacion: String(propuesta.ampliacion),
    })
    guardar(propuesta)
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
          coincide={coincide}
          guardado={analisis.plazo}
          ajustando={ajustando}
          onAceptar={aceptar}
          onAjustar={() => setAjustando((valor) => !valor)}
        />
      )}
      {(ajustando || !sugerencia || bloqueado) && (
      <div className="plazo-campos">
        {CAMPOS.map(({ campo, titulo }) => {
          const invalido = invalidos.some((c) => c.campo === campo)
          return (
          <label key={campo}>
            {titulo}
            <input
              type="number"
              min="0"
              step="1"
              inputMode="numeric"
              value={bloqueado ? analisis.plazo[campo]?.toString() ?? '' : valores[campo]}
              disabled={bloqueado}
              aria-invalid={invalido}
              aria-describedby={invalido ? idError(campo) : undefined}
              // onInput y no onChange: React omite onChange al borrar un "-", porque el valor sigue vacío.
              onInput={(e) => cambiar(campo, e.currentTarget.value, e.currentTarget.validity.badInput)}
            />
          </label>
          )
        })}
      </div>
      )}
      {invalidos.map(({ campo, titulo }) => (
        <p key={campo} id={idError(campo)} className="error" role="alert">
          {titulo}: ingresa días como un entero igual o mayor que cero.
        </p>
      ))}
      {errorVisible && <p className="error" role="alert">{errorVisible}</p>}
      {recomendacion && (
        <div aria-live="polite">
        {invalidos.length > 0 ? (
          <p className="nota">Corrige los días para ver la recomendación.</p>
        ) : errorVisible ? (
          <p className="nota">Los días no se guardaron. Vuelve a intentarlo para ver la recomendación.</p>
        ) : (
        <div className={`recomendacion-resultado ${recomendacion.estado}`}>
          <h3>{TITULOS[recomendacion.estado]}</h3>
          {recomendacion.faltantes.length > 0 && (
            <p>Falta completar: {recomendacion.faltantes.join(', ')}.</p>
          )}
          <dl className="sustento comparacion-plazo">
            <div>
              <dt>Utilidad del presupuesto</dt>
              <dd>
                {recomendacion.utilidad.valor === null ? '—' : monto(recomendacion.utilidad.valor)}
                <small>{recomendacion.utilidad.origen}</small>
              </dd>
            </div>
            <div>
              <dt>Multa estimada</dt>
              <dd>
                {recomendacion.multa.valor === null ? '—' : monto(recomendacion.multa.valor)}
                <small>{recomendacion.multa.origen}</small>
              </dd>
            </div>
          </dl>
          <details className="sustento-plazo">
          <summary>Sustento</summary>
          {recomendacion.motivos.map((motivo) => <p key={motivo}>{motivo}</p>)}
          <dl className="sustento">
            <div>
              <dt>Resultado</dt>
              <dd>
                {recomendacion.resultado.valor === null ? '—' : monto(recomendacion.resultado.valor)}
                <small>{recomendacion.resultado.origen}</small>
              </dd>
            </div>
            <div>
              <dt>Porcentaje del presupuesto sobre el contrato</dt>
              <dd>
                {recomendacion.porcentaje_contrato.valor === null
                  ? '—'
                  : porcentaje(recomendacion.porcentaje_contrato.valor)}
                <small>{recomendacion.porcentaje_contrato.origen}</small>
              </dd>
            </div>
            <div>
              <dt>Tope de aumento</dt>
              <dd>
                {recomendacion.tope_aumento.valor === null
                  ? '—'
                  : porcentaje(recomendacion.tope_aumento.valor)}
                <small>{recomendacion.tope_aumento.origen}</small>
              </dd>
            </div>
            {recomendacion.dias_atraso !== null && (
              <div>
                <dt>Atraso estimado</dt>
                <dd>
                  {cantidad(recomendacion.dias_atraso)} días
                  <small>Días agregados − holgura − ampliación solicitada; mínimo 0.</small>
                </dd>
              </div>
            )}
          </dl>
          {ejecucion && (
            <dl className="sustento">
              <div>
                <dt>Trabajo propio</dt>
                <dd>
                  {porcentaje(ejecucion.propio_porcentaje)}
                  <small>Del costo directo de los trabajos aprobados.</small>
                </dd>
              </div>
              <div>
                <dt>Trabajo subcontratado</dt>
                <dd>
                  {porcentaje(ejecucion.subcontratado_porcentaje)}
                  <small>Del costo directo de los trabajos aprobados. No cambia la recomendación.</small>
                </dd>
              </div>
            </dl>
          )}
          {ejecucion?.aviso && <p className="aviso-subcontratado">{ejecucion.aviso}</p>}
          </details>
        </div>
        )}
        </div>
      )}
    </section>
  )
}

const idError = (campo: Campo) => `plazo-error-${campo}`

/** Vacío es válido: significa que el dato aún falta. */
function esValido(texto: string): boolean {
  return /^\d*$/.test(texto)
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
  /** Los valores guardados son los de la propuesta, aunque lo escrito en los campos sea otra cosa. */
  coincide: boolean
  guardado: Plazo
  ajustando: boolean
  onAceptar: () => void
  onAjustar: () => void
}

function PropuestaPlazo({ sugerencia, aceptada, coincide, guardado, ajustando, onAceptar, onAjustar }: PropuestaProps) {
  const { dias_agregados: dias, holgura, ampliacion, detalle, no_estimados: noEstimados } = sugerencia
  const puedeAceptar = dias.valor !== null
  return (
    <div className="propuesta-plazo">
      <h3>Propuesta del agente</h3>
      {puedeAceptar ? (
        <>
          <p className="propuesta-cifra">
            <strong>{cantidad(ampliacion.valor as number)} días</strong> de ampliación de plazo
          </p>
          <p className="nota">
            Los trabajos agregan {cantidad(dias.valor as number)} días y la holgura cubre {cantidad(holgura.valor as number)}.
          </p>
        </>
      ) : (
        <p className="nota">{dias.origen}</p>
      )}
      {noEstimados.length > 0 && (
        <p className="nota">No se contaron: {noEstimados.join(' ')}</p>
      )}
      {!coincide && CAMPOS.some(({ campo }) => guardado[campo] !== null) && (
        <p className="nota">
          La recomendación usa los valores guardados (
          {CAMPOS.map(({ campo, titulo }) => `${titulo}: ${guardado[campo] ?? '—'}`).join('; ')}
          ), que difieren de esta propuesta.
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
      {puedeAceptar && (
        <details className="calculo-plazo">
          <summary>Cómo se calculó</summary>
          <dl className="sustento">
            <div><dt>Días que agregan los trabajos</dt><dd>{cantidad(dias.valor as number)} días<small>{dias.origen}</small></dd></div>
            <div><dt>Holgura</dt><dd>{cantidad(holgura.valor as number)} días<small>{holgura.origen}</small></dd></div>
            <div><dt>Ampliación de plazo que se pedirá</dt><dd>{cantidad(ampliacion.valor as number)} días<small>{ampliacion.origen}</small></dd></div>
          </dl>
          {detalle.length > 0 && (
            <ul className="nota">
              {detalle.map((d) => (
                <li key={d.id}>{d.descripcion}: {d.calculo} = {cantidad(Math.round(d.dias * 10) / 10)} días</li>
              ))}
            </ul>
          )}
        </details>
      )}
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
              <dd>
                {r.valor === null ? 'No encontrada' : `${cantidad(r.valor)} ${r.unidad}`}
                <small>
                  {r.cita ? `Bases, página ${r.cita.pagina}: “${r.cita.fragmento}”` : r.detalle}
                </small>
              </dd>
            </div>
          ))}
        </dl>
      )}
    </section>
  )
}
