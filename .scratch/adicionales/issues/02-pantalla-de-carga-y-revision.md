# Pantalla de carga y revisión

Status: ready-for-agent
Prioridad: P0
Responsable propuesto: Dev B
Blocked by: decisión "Acordar el contrato de la API"

La persona carga los documentos y resuelve todos los trabajos en una sola pantalla. Parte con el JSON de ejemplo, sin esperar al backend.

- [ ] Carga del presupuesto del contrato, solo `.xlsx`; petición en PDF o pegada; especificaciones en PDF, opcionales. La carga de PDF se hace en [Leer la petición y las especificaciones en PDF](10-leer-pdf.md).
- [ ] Las clases se leen como en la spec: "Precio del contrato" y "Precio convenido".
- [x] Por trabajo: clase, motivo, cantidad, monto, citas y datos que faltan.
- [x] Aprobar, corregir, descartar e ingresar precio o cantidad.
- [x] Confirmar o cambiar la partida sin escribir la cantidad, si la petición ya la trae.
- [ ] Costo directo, gastos generales, utilidades, total neto, IVA, total y porcentaje sobre el contrato.
- [ ] Estados de carga y error visibles; botón para descargar el anexo en Excel.

## Revisión del 19-12-2026

Falta:

- "Precio del contrato" y "Precio convenido": la pantalla dice "Cantidad extra" y "Partida nueva".
- Costo directo, gastos generales, utilidades, IVA y total: solo muestra el total neto y el porcentaje.
- Petición y especificaciones en PDF.
- Textos y ejemplo del anexo: siguen con la constructora y el caso de pintura.
- `detail` de un error 422 llega como lista y la pantalla muestra un mensaje genérico.
