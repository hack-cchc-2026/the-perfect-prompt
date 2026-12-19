# Definir el formato de la solicitud de modificación

Type: prototype
Label: wayfinder:prototype
Status: closed
Assignee: uteau

## Question

¿Cómo se ve la solicitud que descarga el subcontratista, y en qué formato sale?

Hacer un borrador con el caso ficticio y revisarlo, ojalá con el mentor. Debe incluir partida, unidad, cantidad, precio, total neto, efecto en el plazo ingresado por la persona, y citas.

Propuesta: Word (`.docx`), porque la persona lo revisa y ajusta antes de enviarlo.

## Resolución

La solicitud sale en Word (`.docx`), tamaño carta, con la estructura "Presupuesto". Se descartaron la carta en texto corrido y las fichas por trabajo. La eligió uteau; falta mostrarla al mentor.

Borrador de referencia: [presupuesto.docx](../prototipos/solicitud/presupuesto.docx), hecho con `python-docx` en [generar.py](../prototipos/solicitud/generar.py). Es un prototipo: sirve de guía, no es código de producción.

Orden del documento:

1. **Encabezado:** número de solicitud, fecha, de, para, obra y petición a la que responde.
2. **Presupuesto:** una fila por trabajo aprobado y con precio: ítem, partida (o "Nueva"), descripción, unidad, cantidad que se agrega, precio unitario neto, total neto y plazo. Al final, total neto sin IVA y total de días.
3. **Notas:** porcentaje sobre el monto neto del contrato original, plazo en días hábiles y qué precios son propuesta del subcontratista.
4. **Pedido:** "Solicitamos su aprobación por escrito antes de ejecutar estos trabajos."
5. **Respaldo:** por ítem, cita de la petición y de la partida del contrato, o "Sin partida equivalente en el contrato".
6. **Firmas:** subcontratista y respuesta de la constructora (aprueba, rechaza u observa, con número de orden de cambio).

El plazo y el encabezado no existen en la API acordada: ver [Agregar el plazo y el encabezado a la API](08-plazo-y-encabezado-en-la-api.md).
