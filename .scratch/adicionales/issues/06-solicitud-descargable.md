# Anexo descargable en Excel

Status: ready-for-agent
Prioridad: P0
Responsable propuesto: Dev B
Blocked by: 04 (cálculo). El endpoint espera además el esqueleto (01)

Genera el anexo y lo entrega en `GET /analisis/{id}/solicitud`.

Hoja "General":

- [x] Encabezado con mandante, proyecto y dirección copiados del contrato; el que falte queda "Por completar".
- [x] Nombre de la obra extraordinaria, número de anexo y fecha, en celdas por completar.
- [x] Trabajos agrupados por capítulo: ítem, descripción, unidad, cantidad, precio unitario y total.
- [x] Los totales son fórmulas: si la persona cambia una cantidad, todo se recalcula.
- [x] Un precio del contrato lleva una nota con su ítem. Un precio convenido va sin nota, con la leyenda al pie.
- [x] Costo directo, gastos generales, utilidades, total neto, IVA y total.

Hoja "Control Bases":

- [x] Porcentaje sobre el contrato, tope de 20 %, complemento de garantía y nuevo plazo.
- [x] El plazo del contrato y su aumento son celdas editables, en días corridos, y salen vacías; el sistema no los inventa.
- [x] "Nuevo plazo" es una fórmula: muestra "Por completar" hasta que ambas celdas tengan un valor. El 0 cuenta como valor.
- [x] Lo que falta gestionar, con el punto de las bases:
  - Informe técnico del ITO y de la Secretaría de Planificación (30).
  - Aprobación del mandante por acto administrativo, con acuerdo del Concejo cuando corresponda, antes de que venza el plazo de la obra (29 a).
  - Aviso por escrito al Ministerio (29 e).
  - Garantía complementaria dentro de 10 días hábiles desde la total tramitación del acto que aprueba (15.2).
  - Aumentos anteriores, que cuentan para el tope de 20 % (29 y 30).

Pruebas:

- [x] Incluye solo trabajos aprobados y con precio.
- [x] Los totales coinciden con los de la pantalla.
- [x] Sin trabajos aprobados, explica qué falta en vez de generar un documento vacío.

## Comentarios

El anexo se arma en `output/anexo.py` y se descarga desde `app/rutas_anexo.py`. Los tests están en `tests/test_anexo.py`.

- El caso completo de la spec se recalculó en Excel de escritorio y coincide al peso: total $15.870.828, 0,71 % y garantía $793.541. También coinciden 307 líneas con cantidades decimales.
- El ítem del anexo es una numeración propia por capítulo (1, 1.1, 1.2); el ítem del contrato va en la nota del precio.
- Los trabajos sin capítulo van en "Sin capítulo", y los capítulos repetidos se juntan.
- Responde 409 si el análisis no está listo o si no hay trabajos aprobados con precio.
- El archivo se genera sin valores calculados. Excel los calcula al abrirlo, pero en Vista protegida hay que pulsar "Habilitar edición", y una vista previa que no calcula muestra los montos vacíos.

Falta probar la descarga desde la pantalla: es parte de [Flujo completo](07-flujo-completo.md).
