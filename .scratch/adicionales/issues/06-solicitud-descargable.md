# Solicitud de modificación descargable

Status: ready-for-agent
Prioridad: P0
Responsable propuesto: Dev B
Blocked by: 04, decisión "Agregar el plazo y el encabezado a la API"

Genera el documento en el [formato decidido](../../plan-adicionales/issues/05-formato-de-la-solicitud.md) y lo entrega en `GET /analisis/{id}/solicitud`.

- [ ] Incluye solo trabajos aprobados y con precio.
- [ ] Partida, unidad, cantidad, precio, total neto, efecto en el plazo y citas.
- [ ] Los totales coinciden con los de la pantalla; un test lo comprueba.
- [ ] Sin trabajos aprobados, explica qué falta en vez de generar un documento vacío.
