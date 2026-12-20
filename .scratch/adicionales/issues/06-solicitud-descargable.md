# Anexo descargable en Excel

Status: ready-for-agent
Prioridad: P0
Responsable propuesto: Dev B
Blocked by: 04 (cálculo). El endpoint espera además el esqueleto (01)

Genera el anexo y lo entrega en `GET /analisis/{id}/solicitud`.

Hoja "General":

- [ ] Encabezado con mandante, proyecto y dirección, en celdas por completar.
- [ ] Trabajos agrupados por capítulo: ítem, descripción, unidad, cantidad, precio unitario y total.
- [ ] Los totales son fórmulas: si la persona cambia una cantidad, todo se recalcula.
- [ ] Un precio del contrato lleva una nota con su ítem. Un precio convenido va sin nota, con la leyenda al pie.
- [ ] Costo directo, gastos generales, utilidades, total neto, IVA y total.

Hoja "Control Bases":

- [ ] Porcentaje sobre el contrato, tope de 20 %, complemento de garantía y nuevo plazo.
- [ ] El plazo del contrato y su aumento son celdas editables; el sistema no los inventa.
- [ ] Lo que falta gestionar: informe del ITO, aprobación del mandante y aumentos anteriores.

Pruebas:

- [ ] Incluye solo trabajos aprobados y con precio.
- [ ] Los totales coinciden con los de la pantalla.
- [ ] Sin trabajos aprobados, explica qué falta en vez de generar un documento vacío.
