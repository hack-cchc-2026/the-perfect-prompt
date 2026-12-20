import { useEffect, useState } from 'react'
import { cambiarTrabajo, consultarAnalisis, crearAnalisis, modoEjemplo } from './api'
import { Carga } from './Carga'
import { Revision } from './Revision'
import type { Analisis, CambioTrabajo } from './tipos'

const ESPERA_MS = 2000

export default function App() {
  const [contrato, setContrato] = useState<File | null>(null)
  const [peticion, setPeticion] = useState('')
  const [idEnCurso, setIdEnCurso] = useState<string | null>(null)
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
        if (a.estado === 'error') setError(a.error ?? 'No se pudo analizar la petición. Vuelve a intentar.')
        else setAnalisis(a)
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
    if (!contrato) return
    setError(null)
    setEnviando(true)
    try {
      setIdEnCurso(await crearAnalisis(contrato, peticion))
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

  return (
    <>
      {modoEjemplo && (
        <p className="aviso-ejemplo">
          Modo ejemplo: sin servidor conectado. El resultado es siempre el caso ficticio de pintura.
        </p>
      )}
      {analisis ? (
        <Revision
          analisis={analisis}
          contrato={contrato?.name ?? 'Contrato'}
          peticion={peticion}
          onCambiar={cambiar}
          onVolver={() => setAnalisis(null)}
        />
      ) : (
        <Carga
          contrato={contrato}
          peticion={peticion}
          analizando={enviando || idEnCurso !== null}
          error={error}
          onContrato={setContrato}
          onPeticion={setPeticion}
          onAnalizar={analizar}
        />
      )}
    </>
  )
}
