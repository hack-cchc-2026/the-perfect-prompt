// Contrato de la API: .scratch/plan-adicionales/issues/01-acordar-el-contrato-de-la-api.md
// y 10-ajustar-la-api-al-anexo.md

export type Clase = 'ya_cubierto' | 'cantidad_extra' | 'partida_nueva' | 'requiere_revision'
export type Decision = 'pendiente' | 'aprobada' | 'descartada'

export interface Cita {
  documento: string
  fragmento: string
  /** Nula si el documento no es PDF. */
  pagina: number | null
}

export interface Trabajo {
  id: string
  descripcion: string
  capitulo: string | null
  clase: Clase
  motivo: string
  /** Código del ítem en el contrato. */
  partida: string | null
  cantidad_pedida: number | null
  cantidad_extra: number | null
  unidad: string | null
  precio_unitario: number | null
  monto: number | null
  citas: Cita[]
  faltantes: string[]
  decision: Decision
}

export interface Analisis {
  id: string
  estado: 'procesando' | 'listo' | 'error'
  error: string | null
  /** Es el respaldo de la demo: el modelo no se consultó en vivo. */
  grabada: boolean
  total_contrato: number | null
  costo_directo: number | null
  gastos_generales: number | null
  utilidades: number | null
  /** Total neto del anexo. */
  total_adicionales: number | null
  iva: number | null
  total: number | null
  porcentaje: number | null
  trabajos: Trabajo[]
}

/** Lo que carga la persona. La petición va en PDF o pegada, nunca las dos. */
export interface Documentos {
  contrato: File | null
  formaPeticion: 'pdf' | 'texto'
  peticionArchivo: File | null
  peticionTexto: string
  especificaciones: File | null
}

/** Cuerpo del PATCH. `cantidad` es la cantidad adicional que se cobra. */
export interface CambioTrabajo {
  decision?: Decision
  partida?: string | null
  cantidad?: number
  precio_unitario?: number
}
