// Contrato de la API: .scratch/plan-adicionales/issues/01-acordar-el-contrato-de-la-api.md
// y 10-ajustar-la-api-al-anexo.md

export type Clase = 'ya_cubierto' | 'cantidad_extra' | 'partida_nueva' | 'requiere_revision'
export type Decision = 'pendiente' | 'aprobada' | 'descartada'
export type EstadoAnexo = 'pendiente' | 'aprobado' | 'rechazado'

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
  /** Lo ejecuta un tercero. No cambia la decisión, los montos ni la recomendación. */
  subcontratado: boolean
}

/** Respuesta del mandante. Número y fecha son de su documento; nulos si no está aprobado. */
export interface Anexo {
  estado: EstadoAnexo
  documento_numero: string | null
  /** AAAA-MM-DD */
  documento_fecha: string | null
}

export interface ConversionComercial {
  unidad_original: string
  unidad_destino: string
  precio_neto_original: number
  ancho_m: number
  largo_m: number
  superficie_m2: number
  precio_neto_convertido: number
}

export interface Cotizacion {
  conversion?: ConversionComercial | null
  proveedor: string
  producto: string
  url: string
  fragmento: string
  precio_publicado: number
  precio_neto: number | null
  unidad: string
  incluye_iva: boolean | null
  alcance: string
  apta: boolean
  observaciones: string[]
}

export interface CotizacionesTrabajo {
  estado:
    | 'precio_propuesto'
    | 'requiere_validacion'
    | 'sin_precio'
    | 'error'
    | 'modificado_manualmente'
  seleccionada: Cotizacion | null
  alternativas: Cotizacion[]
}

export interface PresupuestoPreliminar {
  total_contrato: number
  costo_directo: number
  gastos_generales: number
  utilidades: number
  total_adicionales: number
  iva: number
  total: number
  porcentaje: number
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
  gastos_generales_porcentaje: number | null
  utilidades_porcentaje: number | null
  /** Total neto del anexo. */
  total_adicionales: number | null
  iva: number | null
  total: number | null
  porcentaje: number | null
  /** Nulo si el análisis no está listo. */
  anexo: Anexo | null
  plazo: Plazo
  /** Nulas si no se cargaron. */
  bases: Bases | null
  recomendacion: Recomendacion | null
  sugerencia: SugerenciaPlazo | null
  /** Nula si no hay trabajos aprobados con monto. */
  ejecucion: Ejecucion | null
  presupuesto_preliminar?: PresupuestoPreliminar | null
  trabajos: Trabajo[]
  cotizaciones?: Record<string, CotizacionesTrabajo>
}

export interface ResultadoPrecioWeb {
  titulo: string
  url: string
  fragmento: string
  precio_mencionado: string | null
  monto_detectado: number | null
  moneda_detectada: string | null
}

export type NombreRegla =
  | 'dias_tramo_inicial'
  | 'tasa_tramo_inicial_por_mil'
  | 'tasa_desde_sexto_porcentaje'
  | 'tope_porcentaje'
  | 'tope_aumento_porcentaje'
  | 'garantia_porcentaje'

/** Regla leída de las bases. Sin `valor` no se encontró, y `detalle` dice por qué. */
export interface ReglaBases {
  nombre: NombreRegla
  unidad: 'días' | '‰' | '%'
  valor: number | null
  cita: Cita | null
  detalle: string | null
}

export interface Bases {
  /** Por qué no se pudieron leer. */
  error: string | null
  reglas: ReglaBases[]
}

export interface Plazo {
  dias_agregados: number | null
  holgura: number | null
  ampliacion: number | null
}

export type CambioPlazo = Partial<Plazo>

export interface Metrica {
  valor: number | null
  origen: string
}

export interface DiasTrabajo {
  id: string
  descripcion: string
  dias: number
  /** Cómo se calculó, por ejemplo "28 m2 ÷ 15 m2/día". */
  calculo: string
}

/** Propuesta del agente. No se guarda: se recalcula con los trabajos aprobados. */
export interface SugerenciaPlazo {
  dias_agregados: Metrica
  holgura: Metrica
  ampliacion: Metrica
  detalle: DiasTrabajo[]
  /** Trabajos aprobados que no se pudieron estimar, con el motivo. */
  no_estimados: string[]
}

export interface Recomendacion {
  estado: 'faltan_datos' | 'no_conviene' | 'conviene_condiciones' | 'conviene'
  faltantes: string[]
  motivos: string[]
  dias_atraso: number | null
  dias_ampliacion_adicional: number | null
  utilidad: Metrica
  multa: Metrica
  resultado: Metrica
  porcentaje_contrato: Metrica
  tope_aumento: Metrica
}

/** Porcentajes del costo directo de los trabajos aprobados; suman 100. */
export interface Ejecucion {
  propio_porcentaje: number
  subcontratado_porcentaje: number
  /** Nulo si no hay trabajos subcontratados aprobados. */
  aviso: string | null
}

/** Una fila del historial de la obra. Sin montos si el análisis no quedó listo. */
export interface ResumenSolicitud {
  id: string
  titulo: string | null
  /** Fecha y hora ISO en UTC. */
  creado_en: string
  estado: 'procesando' | 'listo' | 'error'
  anexo_estado: 'pendiente' | 'aprobado' | 'rechazado' | null
  trabajos: number
  total_adicionales: number | null
  porcentaje: number | null
  recomendacion: Recomendacion['estado'] | null
}

export type TipoDocumento = 'contrato' | 'especificaciones' | 'bases'

/** Obra guardada con sus documentos: sirve para varias solicitudes. */
export interface Obra {
  id: string
  nombre: string
  /** Fecha y hora ISO en UTC. */
  creada_en: string
  documentos: { tipo: TipoDocumento; nombre: string }[]
}

/** Lo que carga la persona. La solicitud va en PDF o pegada, nunca las dos. */
export interface Documentos {
  /** Con una obra guardada no se usan `contrato`, `especificaciones` ni `bases`. */
  obra: Obra | null
  contrato: File | null
  formaPeticion: 'pdf' | 'texto'
  peticionArchivo: File | null
  peticionTexto: string
  especificaciones: File | null
  bases: File | null
}

/** Cuerpo del PATCH del anexo. Aprobar exige número y fecha. */
export interface CambioAnexo {
  estado: EstadoAnexo
  documento_numero?: string
  documento_fecha?: string
}

/** Cuerpo del PATCH. `cantidad` es la cantidad adicional que se cobra. */
export interface CambioTrabajo {
  decision?: Decision
  partida?: string | null
  cantidad?: number
  precio_unitario?: number
  subcontratado?: boolean
}
