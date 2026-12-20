# 01: Nombres del proceso

Status: ready-for-agent
Prioridad: P0
Responsable propuesto: uteau
Blocked by: ninguno

## Qué construir

La pantalla, los mensajes y el Excel usan los términos de `GLOSSARY.md`: el mandante envía una **solicitud**, el contratista responde con un **presupuesto** y el **anexo** es lo que ambos firman al final.

## Criterios de aceptación

- [ ] Donde la pantalla y los mensajes de error dicen "petición", dicen "solicitud".
- [ ] El Excel que descarga el contratista se llama "presupuesto" en el botón, el nombre del archivo, los títulos y las advertencias.
- [ ] El presupuesto ya contratado se nombra siempre "presupuesto del contrato".
- [ ] La respuesta del mandante se refiere al presupuesto; "anexo" aparece solo para el documento firmado.
- [ ] Las rutas, los campos y los valores de la API no cambian.
- [ ] El prompt del modelo no cambia: el respaldo grabado sigue sirviendo.
- [ ] Los tests y la compilación del frontend pasan.
