// Contrato de la API: .scratch/plan-adicionales/issues/01-acordar-el-contrato-de-la-api.md

export type Clase = 'ya_cubierto' | 'cantidad_extra' | 'partida_nueva' | 'requiere_revision'
export type Decision = 'pendiente' | 'aprobada' | 'descartada'

export interface Cita {
  documento: string
  fragmento: string
}

export interface Trabajo {
  id: string
  descripcion: string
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
  total_contrato: number | null
  total_adicionales: number | null
  porcentaje: number | null
  trabajos: Trabajo[]
}

/** Cuerpo del PATCH. `cantidad` es la cantidad adicional que se cobra. */
export interface CambioTrabajo {
  decision?: Decision
  partida?: string | null
  cantidad?: number
  precio_unitario?: number
}
