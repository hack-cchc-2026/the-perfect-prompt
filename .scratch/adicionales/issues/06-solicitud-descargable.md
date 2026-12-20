# Anexo descargable en Excel

Status: ready-for-agent
Prioridad: P0
Responsable propuesto: Dev B
Blocked by: 04 (cálculo). El endpoint espera además el esqueleto (01)

Genera el anexo y lo entrega en `GET /analisis/{id}/solicitud`.

Hoja "General":

- [ ] Encabezado con mandante, proyecto y dirección copiados del contrato; el que falte queda "Por completar".
- [ ] Nombre de la obra extraordinaria, número de anexo y fecha, en celdas por completar.
- [ ] Trabajos agrupados por capítulo: ítem, descripción, unidad, cantidad, precio unitario y total.
- [ ] Los totales son fórmulas: si la persona cambia una cantidad, todo se recalcula.
- [ ] Un precio del contrato lleva una nota con su ítem. Un precio convenido va sin nota, con la leyenda al pie.
- [ ] Costo directo, gastos generales, utilidades, total neto, IVA y total.

Hoja "Control Bases":

- [ ] Porcentaje sobre el contrato, tope de 20 %, complemento de garantía y nuevo plazo.
- [ ] El plazo del contrato y su aumento son celdas editables, en días corridos, y salen vacías; el sistema no los inventa.
- [ ] "Nuevo plazo" es una fórmula: muestra "Por completar" hasta que ambas celdas tengan un valor. El 0 cuenta como valor.
- [ ] Lo que falta gestionar, con el punto de las bases:
  - Informe técnico del ITO y de la Secretaría de Planificación (30).
  - Aprobación del mandante por acto administrativo, con acuerdo del Concejo cuando corresponda, antes de que venza el plazo de la obra (29 a).
  - Aviso por escrito al Ministerio (29 e).
  - Garantía complementaria dentro de 10 días hábiles desde la total tramitación del acto que aprueba (15.2).
  - Aumentos anteriores, que cuentan para el tope de 20 % (29 y 30).

Pruebas:

- [ ] Incluye solo trabajos aprobados y con precio.
- [ ] Los totales coinciden con los de la pantalla.
- [ ] Sin trabajos aprobados, explica qué falta en vez de generar un documento vacío.
