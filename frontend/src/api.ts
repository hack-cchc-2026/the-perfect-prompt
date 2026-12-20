import * as ejemplo from './ejemplo'
import type { Analisis, CambioTrabajo } from './tipos'

const BASE = (import.meta.env.VITE_API_URL ?? '').replace(/\/$/, '')

export const modoEjemplo = BASE === ''

async function pedir<T>(ruta: string, opciones?: RequestInit): Promise<T> {
  let respuesta: Response
  try {
    respuesta = await fetch(BASE + ruta, opciones)
  } catch {
    throw new Error('No hay conexión con el servidor. Revisa que esté corriendo y vuelve a intentar.')
  }
  if (!respuesta.ok) {
    const cuerpo = await respuesta.json().catch(() => null)
    throw new Error(
      typeof cuerpo?.detail === 'string'
        ? cuerpo.detail
        : `El servidor respondió con un error (${respuesta.status}). Vuelve a intentar.`,
    )
  }
  return respuesta.json()
}

export async function crearAnalisis(contrato: File, peticion: string): Promise<string> {
  if (modoEjemplo) return ejemplo.crear()
  const datos = new FormData()
  datos.append('contrato', contrato)
  datos.append('peticion', peticion)
  const { id } = await pedir<{ id: string }>('/analisis', { method: 'POST', body: datos })
  return id
}

export function consultarAnalisis(id: string): Promise<Analisis> {
  return modoEjemplo ? ejemplo.consultar() : pedir(`/analisis/${id}`)
}

export function cambiarTrabajo(id: string, trabajoId: string, cambio: CambioTrabajo): Promise<Analisis> {
  if (modoEjemplo) return ejemplo.cambiar(trabajoId, cambio)
  return pedir(`/analisis/${id}/trabajos/${trabajoId}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(cambio),
  })
}

export function urlSolicitud(id: string): string {
  return `${BASE}/analisis/${id}/solicitud`
}
