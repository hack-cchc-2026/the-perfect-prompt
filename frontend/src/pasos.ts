export const PASOS = [
  { id: 'documentos', nombre: 'Documentos' },
  { id: 'revision', nombre: 'Revisión' },
  { id: 'recomendacion', nombre: 'Recomendación' },
  { id: 'respuesta', nombre: 'Respuesta' },
] as const

export type Paso = (typeof PASOS)[number]['id']

/** El análisis y el paso quedan en la URL como `#id/paso`: se retoman al recargar. */
export function leerUrl(): { id: string | null; paso: Paso } {
  const [id, paso] = location.hash.slice(1).split('/')
  return { id: id || null, paso: PASOS.find((p) => p.id === paso)?.id ?? 'revision' }
}

export function dejarEnUrl(id: string | null, paso: Paso) {
  history.replaceState(null, '', id ? `#${id}/${paso}` : location.pathname + location.search)
}
