import { useEffect, useRef, useState } from 'react'
import {
  cambiarPlazo, cambiarTrabajo, consultarAnalisis, crearAnalisis, guardarObra, listarObras, modoEjemplo,
} from './api'
import { Barra } from './Barra'
import { Carga } from './Carga'
import { cantidad, monto } from './formato'
import { Pantalla } from './Pantalla'
import { dejarEnUrl, leerUrl, type Paso } from './pasos'
import { Presupuesto } from './Presupuesto'
import { RecomendacionPlazo, ReglasBases } from './RecomendacionPlazo'
import { Respuesta } from './Respuesta'
import { Revision } from './Revision'
import type { Analisis, CambioPlazo, CambioTrabajo, Documentos, Obra } from './tipos'

const ESPERA_MS = 2000

const SIN_SOLICITUD = { formaPeticion: 'pdf', peticionArchivo: null, peticionTexto: '' } as const

const SIN_DOCUMENTOS: Documentos = {
  obra: null,
  contrato: null,
  especificaciones: null,
  bases: null,
  ...SIN_SOLICITUD,
}

const INICIAL = modoEjemplo ? { id: null, paso: 'documentos' as Paso } : leerUrl()

export default function App() {
  const [obras, setObras] = useState<Obra[]>([])
  const [documentos, setDocumentos] = useState(SIN_DOCUMENTOS)
  /** Los del análisis abierto: el formulario puede cambiar después. Nulo si se retomó desde la URL. */
  const [analizados, setAnalizados] = useState<Documentos | null>(null)
  const [idEnCurso, setIdEnCurso] = useState<string | null>(INICIAL.id)
  const [enviando, setEnviando] = useState(false)
  const [analisis, setAnalisis] = useState<Analisis | null>(null)
  const [paso, setPaso] = useState<Paso>('documentos')
  const [plazosGuardando, setPlazosGuardando] = useState(0)
  const [error, setError] = useState<string | null>(null)
  const pasoAlTerminar = useRef<Paso>(INICIAL.paso)
  const contenido = useRef<HTMLElement>(null)
  const primeraVez = useRef(true)

  useEffect(() => {
    let activo = true
    listarObras()
      .then((guardadas) => {
        if (!activo) return
        setObras(guardadas)
        setDocumentos((d) => (d.obra || d.contrato ? d : { ...d, obra: guardadas[0] ?? null }))
      })
      .catch((e) => activo && setError((e as Error).message))
    return () => {
      activo = false
    }
  }, [])

  useEffect(() => {
    if (!idEnCurso) return
    let activo = true
    let reloj: ReturnType<typeof setTimeout>

    async function consultar(id: string) {
      try {
        const a = await consultarAnalisis(id)
        if (!activo) return
        if (a.estado === 'procesando') {
          reloj = setTimeout(() => consultar(id), ESPERA_MS)
          return
        }
        if (a.estado === 'error') setError(a.error ?? 'No se pudo analizar la solicitud. Vuelve a intentar.')
        else {
          setAnalisis(a)
          setPaso(pasoAlTerminar.current)
          if (!modoEjemplo) dejarEnUrl(a.id, pasoAlTerminar.current)
        }
      } catch (e) {
        if (!activo) return
        setError((e as Error).message)
      }
      setIdEnCurso(null)
    }

    consultar(idEnCurso)
    return () => {
      activo = false
      clearTimeout(reloj)
    }
  }, [idEnCurso])

  // Al cambiar de paso, el teclado y el lector de pantalla parten del título nuevo.
  useEffect(() => {
    if (primeraVez.current) {
      primeraVez.current = false
      return
    }
    window.scrollTo(0, 0)
    contenido.current?.querySelector<HTMLElement>('.pantalla:not([hidden]) h1')?.focus({ preventScroll: true })
  }, [paso])

  function ir(destino: Paso) {
    setPaso(destino)
    if (analisis && !modoEjemplo) dejarEnUrl(analisis.id, destino)
  }

  function nuevaSolicitud() {
    setAnalisis(null)
    setAnalizados(null)
    setError(null)
    // La obra se mantiene: la próxima solicitud suele ser de la misma.
    setDocumentos((d) => ({ ...d, ...SIN_SOLICITUD }))
    setPaso('documentos')
    if (!modoEjemplo) dejarEnUrl(null, 'documentos')
  }

  async function analizar() {
    setError(null)
    setEnviando(true)
    try {
      let d = documentos
      if (!d.obra && !modoEjemplo) {
        const obra = await guardarObra(d)
        d = { ...d, obra, contrato: null, especificaciones: null, bases: null }
        setObras((guardadas) => [obra, ...guardadas.filter((o) => o.id !== obra.id)])
        setDocumentos(d)
      }
      const id = await crearAnalisis(d)
      pasoAlTerminar.current = 'revision'
      setAnalisis(null)
      setAnalizados(d)
      setIdEnCurso(id)
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setEnviando(false)
    }
  }

  async function cambiar(trabajoId: string, cambio: CambioTrabajo) {
    if (!analisis) return
    setAnalisis(await cambiarTrabajo(analisis.id, trabajoId, cambio))
  }

  async function guardarPlazo(cambio: CambioPlazo) {
    if (!analisis) return
    setPlazosGuardando((n) => n + 1)
    try {
      setAnalisis(await cambiarPlazo(analisis.id, cambio))
    } finally {
      setPlazosGuardando((n) => n - 1)
    }
  }

  const analizando = enviando || idEnCurso !== null
  const bloqueado = analisis?.anexo?.estado === 'aprobado'

  return (
    <div className="app">
      <Barra
        paso={paso}
        hayAnalisis={analisis !== null}
        obra={(analisis ? analizados : documentos)?.obra?.nombre ?? null}
        bloqueada={analizando}
        onIr={ir}
        onNueva={nuevaSolicitud}
      />
      <main ref={contenido}>
        {modoEjemplo && (
          <p className="aviso-ejemplo">
            Modo ejemplo: sin servidor conectado. El resultado es siempre el caso ficticio del escenario exterior.
          </p>
        )}
        {analisis?.grabada && (
          <p className="aviso-ejemplo aviso-fijo">Respuesta grabada: el modelo no se consultó en vivo.</p>
        )}

        <Pantalla
          titulo="¿Qué te pide el mandante?"
          bajada="Guarda los documentos de la obra una vez. Después, solo cargas cada solicitud."
          visible={paso === 'documentos'}
        >
          <Carga
            obras={obras}
            documentos={documentos}
            analizando={analizando}
            error={error}
            onCambiar={(cambio) => setDocumentos((d) => ({ ...d, ...cambio }))}
            onAnalizar={analizar}
          />
        </Pantalla>

        {analisis && (
          <div key={analisis.id}>
            <Pantalla
              titulo="Revisa cada trabajo pedido"
              bajada={`Presupuesto del contrato por ${monto(analisis.total_contrato ?? 0)} netos.`}
              visible={paso === 'revision'}
            >
              <Revision analisis={analisis} documentos={analizados} onCambiar={cambiar} />
              <Pie texto={textoPendientes(analisis)}>
                <button type="button" className="principal" onClick={() => ir('recomendacion')}>Ver recomendación</button>
              </Pie>
            </Pantalla>

            <Pantalla
              titulo="¿Te conviene aceptar?"
              bajada="Completa los días y compara la utilidad con la multa. La decisión es tuya."
              visible={paso === 'recomendacion'}
            >
              <div className="columnas ancha">
                <RecomendacionPlazo analisis={analisis} bloqueado={bloqueado} onCambiar={guardarPlazo} />
                <div className="pila">
                  <Presupuesto analisis={analisis} />
                  {analisis.bases && <ReglasBases bases={analisis.bases} />}
                </div>
              </div>
              <Pie texto="Puedes volver a cambiar los trabajos o los días cuando quieras.">
                <button type="button" onClick={() => ir('revision')}>Volver a la revisión</button>
                <button type="button" className="principal" onClick={() => ir('respuesta')}>Preparar respuesta</button>
              </Pie>
            </Pantalla>

            <Pantalla
              titulo="Responde al mandante"
              bajada="Descarga los documentos, revísalos y envíalos tú. Aquí no se envía nada."
              visible={paso === 'respuesta'}
            >
              <Respuesta
                analisis={analisis}
                guardandoPlazo={plazosGuardando > 0}
                onActualizar={setAnalisis}
              />
              <Pie texto="">
                <button type="button" onClick={() => ir('recomendacion')}>Volver a la recomendación</button>
              </Pie>
            </Pantalla>
          </div>
        )}
      </main>
    </div>
  )
}

function Pie({ texto, children }: { texto: string; children: React.ReactNode }) {
  return (
    <footer className="pie">
      <p className="nota">{texto}</p>
      <div>{children}</div>
    </footer>
  )
}

function textoPendientes({ trabajos }: Analisis): string {
  const faltan = trabajos.filter((t) => t.decision === 'pendiente' && t.clase !== 'ya_cubierto').length
  if (faltan === 0) return 'No quedan trabajos por decidir.'
  return faltan === 1 ? 'Falta 1 trabajo por decidir.' : `Faltan ${cantidad(faltan)} trabajos por decidir.`
}
