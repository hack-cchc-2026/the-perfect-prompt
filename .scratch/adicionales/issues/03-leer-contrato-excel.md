# Leer el contrato en Excel

Status: ready-for-agent
Prioridad: P0
Responsable propuesto: Dev A
Blocked by: 01

Entra un `.xlsx` y salen partidas con código, descripción, unidad, cantidad, precio unitario y celda de origen.

- [x] Tests primero, con el contrato ficticio de la spec, que se crea aquí en `data/sample/`.
- [x] El contrato de ejemplo es el presupuesto completo del centro cultural, con nombres ficticios y precios rotulados como simulados.
- [x] Entrega el total neto leído de la fila "TOTAL NETO": no es la suma de las partidas, porque incluye recargos y equipos.
- [x] Entrega mandante, proyecto y dirección del encabezado. El que falte queda nulo, sin error.
- [x] Ignora títulos de capítulo y partidas "INCLUIDO EN GASTOS GENERALES".
- [x] Lee números con formato chileno (`1.250,5`).
- [x] Un presupuesto que no es `.xlsx` se rechaza con el mensaje "El presupuesto del contrato debe estar en Excel (.xlsx). Si lo tienes en PDF, copia las partidas a una planilla". La petición y las especificaciones sí se aceptan en PDF.
- [x] Si falta una columna obligatoria, muestra un error claro y no inventa valores.

## Solicitud para Ángel

Pendiente de su confirmación. La pide uteau, para el encabezado del [anexo en Excel](06-solicitud-descargable.md).

- **Qué:** entregar también mandante, proyecto y dirección. En el presupuesto de la demo están en las filas 2 a 4, con los rótulos "MANDANTE", "PROYECTO" y "DIRECCION".
- **Si falta alguno:** va nulo, sin error; el anexo muestra "Por completar".
- **Guardado:** quedan junto al análisis, porque el anexo se genera después de leer el contrato.
- **API:** no cambia; estos datos no salen en el JSON.
- **Si no alcanza el tiempo:** se omite y la demo funciona igual.

Decisión: [Agregar el plazo y el encabezado a la API](../../plan-adicionales/issues/08-plazo-y-encabezado-en-la-api.md).

## Revisión del 19-12-2026

`leer_presupuesto` pasa sus tests, pero no abre el presupuesto de la demo:

- Los títulos del archivo son "Item", "DESCRIPCION", "Unid", "Cant", "P. unitario" y "Total".
- No reconoce "INCLUIDO EN GASTO GENERALES", escrito en la columna de unidad.
- Falla con partidas sin precio propio ("Inc precio puerta", "Inc precio Hormigon", "Incluido precio WC") y con un título que trae un espacio en la unidad (2.2).
- Un texto con punto decimal, como "9.3", se lee 93.

Falta el presupuesto de ejemplo en `data/sample/`, con mandante, proyecto y dirección ficticios: el original nombra a una entidad real.

### Corregido el 19-12-2026

- `data/sample/presupuesto-centro-cultural.xlsx` es el presupuesto completo con nombres ficticios. Conserva las fórmulas y sus valores calculados.
- El lector entrega 165 partidas y un total neto de 1.880.613.260. Costo directo, recargos y equipamiento reconstruyen ese total.
- Las cuatro fallas de la revisión tienen test. Un dato faltante o no válido da un error con su fila, y un `.xlsx` dañado, un mensaje claro.
- Si se edita el archivo con `openpyxl`, se pierden los valores calculados: hay que abrirlo y guardarlo en Excel.
