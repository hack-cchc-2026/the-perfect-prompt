import { useEffect, useState } from 'react'
import { cambiarPlazo, cambiarTrabajo, consultarAnalisis, crearAnalisis, modoEjemplo } from './api'
import { Carga } from './Carga'
import { Revision } from './Revision'
import type { Analisis, CambioPlazo, CambioTrabajo, Documentos } from './tipos'

const ESPERA_MS = 2000

const SIN_DOCUMENTOS: Documentos = {
  contrato: null,
  formaPeticion: 'pdf',
  peticionArchivo: null,
  peticionTexto: '',
  especificaciones: null,
  bases: null,
}

/** El análisis abierto queda en la URL: se retoma al recargar o al llegar la respuesta del mandante. */
function idEnUrl(): string | null {
  return modoEjemplo ? null : location.hash.slice(1) || null
}

function dejarEnUrl(id: string | null) {
  if (!modoEjemplo) history.replaceState(null, '', id ? `#${id}` : location.pathname + location.search)
}

export default function App() {
  const [documentos, setDocumentos] = useState(SIN_DOCUMENTOS)
  const [idEnCurso, setIdEnCurso] = useState<string | null>(idEnUrl)
  const [enviando, setEnviando] = useState(false)
  const [analisis, setAnalisis] = useState<Analisis | null>(null)
  const [error, setError] = useState<string | null>(null)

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
          dejarEnUrl(a.id)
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

  async function analizar() {
    setError(null)
    setEnviando(true)
    try {
      setIdEnCurso(await crearAnalisis(documentos))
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
    setAnalisis(await cambiarPlazo(analisis.id, cambio))
  }

  return (
    <>
      {modoEjemplo && (
        <p className="aviso-ejemplo">
          Modo ejemplo: sin servidor conectado. El resultado es siempre el caso ficticio del escenario exterior.
        </p>
      )}
      {analisis?.grabada && (
        <p className="aviso-ejemplo aviso-fijo">Respuesta grabada: el modelo no se consultó en vivo.</p>
      )}
      {analisis ? (
        <Revision
          analisis={analisis}
          documentos={documentos}
          onCambiar={cambiar}
          onCambiarPlazo={guardarPlazo}
          onActualizar={setAnalisis}
          onVolver={() => {
            setAnalisis(null)
            dejarEnUrl(null)
          }}
        />
      ) : (
        <Carga
          documentos={documentos}
          analizando={enviando || idEnCurso !== null}
          error={error}
          onCambiar={(cambio) => setDocumentos((d) => ({ ...d, ...cambio }))}
          onAnalizar={analizar}
        />
      )}
    </>
  )
}
