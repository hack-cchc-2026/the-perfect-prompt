import * as ejemplo from './ejemplo'
import type {
  Analisis,
  CambioAnexo,
  CambioPlazo,
  CambioTrabajo,
  Documentos,
  Obra,
  ResultadoPrecioWeb,
  ResumenSolicitud,
  TipoDocumento,
} from './tipos'

const BASE = (import.meta.env.VITE_API_URL ?? '').replace(/\/$/, '')

export const modoEjemplo = BASE === ''

const CAMPOS: Record<string, string> = {
  contrato: 'el presupuesto del contrato',
  peticion: 'la solicitud',
  peticion_archivo: 'la solicitud en PDF',
  especificaciones: 'las especificaciones',
  bases: 'las bases',
  partida: 'el ítem del presupuesto del contrato',
  cantidad: 'la cantidad',
  precio_unitario: 'el precio',
  decision: 'la decisión',
  subcontratado: 'si el trabajo es propio o subcontratado',
  estado: 'el estado del presupuesto',
  documento_numero: 'el número del documento',
  documento_fecha: 'la fecha del documento',
}

/** `detail` es un texto o, en un 422 de FastAPI, una lista de errores por campo. */
function leerDetalle(detalle: unknown): string | null {
  if (typeof detalle === 'string') return detalle.trim() || null
  if (!Array.isArray(detalle)) return null
  const campos = detalle.map((e) => CAMPOS[e?.loc?.[1]]).filter(Boolean)
  return campos.length > 0 ? `Revisa ${[...new Set(campos)].join(', ')}: falta o no es válido.` : null
}

async function solicitar(ruta: string, opciones?: RequestInit): Promise<Response> {
  let respuesta: Response
  try {
    respuesta = await fetch(BASE + ruta, opciones)
  } catch {
    throw new Error('No hay conexión con el servidor. Revisa que esté corriendo y vuelve a intentar.')
  }
  if (!respuesta.ok) {
    const cuerpo = await respuesta.json().catch(() => null)
    throw new Error(
      leerDetalle(cuerpo?.detail) ?? `El servidor respondió con un error (${respuesta.status}). Vuelve a intentar.`,
    )
  }
  return respuesta
}

async function pedir<T>(ruta: string, opciones?: RequestInit): Promise<T> {
  const respuesta = await solicitar(ruta, opciones)
  try {
    return await respuesta.json()
  } catch {
    throw new Error('No se pudo leer la respuesta del servidor. Vuelve a intentar.')
  }
}

function agregarDocumentosDeObra(datos: FormData, d: Documentos) {
  if (d.contrato) datos.append('contrato', d.contrato)
  if (d.especificaciones) datos.append('especificaciones', d.especificaciones)
  if (d.bases) datos.append('bases', d.bases)
}

/** La última guardada va primero. El modo ejemplo no guarda obras. */
export async function listarObras(): Promise<Obra[]> {
  return modoEjemplo ? [] : pedir('/obras')
}

/** Las solicitudes ya analizadas de una obra, la última primero. */
export async function listarSolicitudes(obraId: string): Promise<ResumenSolicitud[]> {
  return modoEjemplo ? [] : pedir(`/obras/${obraId}/analisis`)
}

export function guardarObra(d: Documentos): Promise<Obra> {
  if (modoEjemplo && d.contrato) {
    const documentos = (['contrato', 'especificaciones', 'bases'] as const).flatMap((tipo) =>
      d[tipo] ? [{ tipo, nombre: d[tipo].name }] : [],
    )
    return Promise.resolve({ id: 'ejemplo', nombre: d.contrato.name.replace(/\.xlsx$/i, ''), creada_en: new Date().toISOString(), documentos })
  }
  const datos = new FormData()
  agregarDocumentosDeObra(datos, d)
  return pedir('/obras', { method: 'POST', body: datos })
}

/** Cambia un documento de la obra, o carga uno que faltaba. El nombre de la obra no cambia. */
export function reemplazarDocumento(obraId: string, tipo: TipoDocumento, archivo: File): Promise<Obra> {
  const datos = new FormData()
  datos.append('archivo', archivo)
  return pedir(`/obras/${obraId}/documentos/${tipo}`, { method: 'PUT', body: datos })
}

export async function crearAnalisis(d: Documentos): Promise<string> {
  if (modoEjemplo) return ejemplo.crear()
  const datos = new FormData()
  if (d.obra) datos.append('obra_id', d.obra.id)
  else agregarDocumentosDeObra(datos, d)
  if (d.formaPeticion === 'texto') datos.append('peticion', d.peticionTexto)
  else if (d.peticionArchivo) datos.append('peticion_archivo', d.peticionArchivo)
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

export function cambiarAnexo(id: string, cambio: CambioAnexo): Promise<Analisis> {
  if (modoEjemplo) return ejemplo.cambiarAnexo(cambio)
  return pedir(`/analisis/${id}/anexo`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(cambio),
  })
}

export function cambiarPlazo(id: string, cambio: CambioPlazo): Promise<Analisis> {
  if (modoEjemplo) return ejemplo.cambiarPlazo(cambio)
  return pedir(`/analisis/${id}/plazo`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(cambio),
  })
}

export function cotizarTrabajo(id: string, trabajoId: string, consulta: string): Promise<Analisis> {
  if (modoEjemplo) return Promise.reject(new Error('La búsqueda de precios requiere conectar el servidor.'))
  return pedir(`/analisis/${id}/trabajos/${trabajoId}/cotizar`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ consulta }),
  })
}

export async function buscarPrecios(query: string): Promise<ResultadoPrecioWeb[]> {
  if (modoEjemplo) throw new Error('La búsqueda web requiere conectar el servidor.')
  const respuesta = await pedir<{ resultados: ResultadoPrecioWeb[] }>('/precios/buscar', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query }),
  })
  return respuesta.resultados
}

export function descargarAnexo(id: string): Promise<void> {
  return descargar(`/analisis/${id}/solicitud`, 'presupuesto.xlsx')
}

export function descargarCarta(id: string): Promise<void> {
  return descargar(`/analisis/${id}/carta`, 'carta-al-mandante.docx')
}

/** Se baja con `fetch` para mostrar un error en la pantalla en vez de salir de ella. */
async function descargar(ruta: string, nombre: string): Promise<void> {
  const archivo = await (await solicitar(ruta)).blob()
  const url = URL.createObjectURL(archivo)
  const enlace = document.createElement('a')
  enlace.href = url
  enlace.download = nombre
  enlace.click()
  setTimeout(() => URL.revokeObjectURL(url), 10_000)
}
