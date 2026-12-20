import { useRef, useState } from 'react'
import { descargarCarta, modoEjemplo } from './api'
import { cantidad, monto, porcentaje } from './formato'
import { Icono } from './Icono'
import type { Analisis, Bases, CambioPlazo, NombreRegla, Plazo, Recomendacion } from './tipos'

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

  return (
    <section className="recomendacion" aria-labelledby="recomendacion-titulo">
      <h2 id="recomendacion-titulo">Recomendación según el plazo</h2>
      <p className="nota">
        La multa se calcula sobre el total neto del contrato. El sustento indica de dónde sale cada regla; esta estimación
        orienta, pero la decisión final es de la persona.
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
      <Carta analisis={analisis} ampliacion={valores.ampliacion} />
      {analisis.bases && <ReglasBases bases={analisis.bases} />}
    </section>
  )
}

/** `ampliacion` es lo que se ve en el campo: la carta espera a que sea lo guardado. */
function Carta({ analisis, ampliacion }: { analisis: Analisis; ampliacion: string }) {
  const [descargando, setDescargando] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const hayAprobados = analisis.trabajos.some((t) => t.decision === 'aprobada')
  const plazoGuardado = (ampliacion === '' ? null : Number(ampliacion)) === analisis.plazo.ampliacion

  let impedimento: string | null = null
  if (!hayAprobados) impedimento = 'Aprueba al menos un trabajo para descargar la carta.'
  else if (modoEjemplo) impedimento = 'Requiere el servidor conectado.'
  else if (!plazoGuardado) impedimento = 'La ampliación de plazo aún no se guarda.'

  async function descargar() {
    setError(null)
    setDescargando(true)
    try {
      await descargarCarta(analisis.id)
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setDescargando(false)
    }
  }

  return (
    <div className="carta">
      <button type="button" disabled={impedimento !== null || descargando} onClick={descargar}>
        <Icono tipo="descargar" /> {descargando ? 'Descargando…' : 'Descargar carta'}
      </button>
      <p className="nota">
        {impedimento ?? 'Carta al mandante en Word. Revísala, complétala y envíala tú junto con el presupuesto.'}
      </p>
      {error && <p className="error" role="alert">{error}</p>}
    </div>
  )
}

function ReglasBases({ bases }: { bases: Bases }) {
  return (
    <div className="reglas-bases">
      <h3>Reglas leídas de las bases</h3>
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
    </div>
  )
}
