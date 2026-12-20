# Leer el contrato en Excel

Status: ready-for-agent
Prioridad: P0
Responsable propuesto: Dev A
Blocked by: 01

Entra un `.xlsx` y salen partidas con código, descripción, unidad, cantidad, precio unitario y celda de origen.

- [ ] Tests primero, con el contrato ficticio de la spec, que se crea aquí en `data/sample/`.
- [ ] El contrato de ejemplo es el presupuesto completo del centro cultural, con nombres ficticios y precios rotulados como simulados.
- [ ] Entrega el total neto leído de la fila "TOTAL NETO": no es la suma de las partidas, porque incluye recargos y equipos.
- [ ] Entrega mandante, proyecto y dirección del encabezado. El que falte queda nulo, sin error.
- [ ] Ignora títulos de capítulo y partidas "INCLUIDO EN GASTOS GENERALES".
- [ ] Lee números con formato chileno (`1.250,5`).
- [ ] Un presupuesto que no es `.xlsx` se rechaza con el mensaje "El presupuesto del contrato debe estar en Excel (.xlsx). Si lo tienes en PDF, copia las partidas a una planilla". La petición y las especificaciones sí se aceptan en PDF.
- [ ] Si falta una columna obligatoria, muestra un error claro y no inventa valores.

## Solicitud para Ángel

Pendiente de su confirmación. La pide uteau, para el encabezado del [anexo en Excel](06-solicitud-descargable.md).

- **Qué:** entregar también mandante, proyecto y dirección. En el presupuesto de la demo están en las filas 2 a 4, con los rótulos "MANDANTE", "PROYECTO" y "DIRECCION".
- **Si falta alguno:** va nulo, sin error; el anexo muestra "Por completar".
- **Guardado:** quedan junto al análisis, porque el anexo se genera después de leer el contrato.
- **API:** no cambia; estos datos no salen en el JSON.
- **Si no alcanza el tiempo:** se omite y la demo funciona igual.

Decisión: [Agregar el plazo y el encabezado a la API](../../plan-adicionales/issues/08-plazo-y-encabezado-en-la-api.md).
