# Registro de correcciones y seguimiento

Status: ready-for-agent
Prioridad: P1
Responsable propuesto: Dev B
Blocked by: 07, decisión "Elegir la base de datos en la nube"

- [ ] Los análisis y las correcciones se guardan en la base de datos en la nube.
- [x] Cada corrección guarda valor anterior, valor nuevo y fecha, y sobrevive a un reinicio.
- [x] Estado pendiente, aprobado o rechazado con un clic.
- [x] Aprobar pide número y fecha del documento del mandante.
- [x] El aviso de la spec aparece mientras el anexo esté pendiente.

## Avance del 19-12-2026

- El seguimiento y el historial se guardan en SQLite, dentro de cada análisis. Los análisis anteriores abren como pendientes.
- `PATCH /analisis/{id}/anexo` cambia el estado. Con el anexo aprobado no se corrigen trabajos; si estaba rechazado, corregir uno lo deja pendiente.
- El historial también registra los cambios de estado y del documento. No se muestra en la API ni en pantalla.
- Confirmar el mismo ítem o cantidad queda en el historial si cambia la clase o el monto.
- El ID del análisis queda en la URL: al recargar o abrir el enlace se retoma.
- Falta elegir la base de datos en la nube (decisión 07) y guardar ahí los análisis y las correcciones.
