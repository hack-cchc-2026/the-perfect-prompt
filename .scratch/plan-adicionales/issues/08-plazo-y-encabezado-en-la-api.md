# Agregar el plazo y el encabezado a la API

Type: grilling
Label: wayfinder:grilling
Status: closed
Assignee: uteau

## Question

¿Cómo llegan al backend los datos de la solicitud que hoy no están en la API? Participan ambos desarrolladores, porque cambia lo resuelto en [Acordar el contrato de la API](01-acordar-el-contrato-de-la-api.md).

1. **Plazo:** el borrador muestra días hábiles por trabajo y su suma. Propuesta: campo `plazo_dias` en cada trabajo, ingresado por la persona en el `PATCH`. Por cerrar: la suma supone que los trabajos no se hacen en paralelo; ¿puede la persona corregir el total?
2. **Encabezado:** obra, subcontratista, constructora, contacto, firmante, número de solicitud y fecha de la petición. Propuesta para P0: dejarlos como campos por completar en Word, sin cambiar la API.

## Resolución

Lo decidió uteau el 19-12-2026. Las rutas y el JSON de la API no cambian: estos datos se completan en el Excel. La pregunta es anterior a [Cambiar la demo al anexo del mandante](09-cambiar-la-demo-al-anexo.md), que reemplazó el Word.

1. **Plazo:** un solo aumento para todo el anexo, en días corridos, que la persona escribe en la hoja "Control Bases". No hay `plazo_dias` por trabajo, así que no se suman plazos de trabajos que se hacen en paralelo.
2. **Plazo sin completar:** el plazo del contrato y su aumento salen vacíos. "Nuevo plazo" muestra "Por completar" hasta que ambos tengan un valor. Si no hay aumento, la persona escribe 0.
3. **Encabezado:** mandante, proyecto y dirección se copian del Excel del contrato. El que no se encuentre queda "Por completar".
4. **Otros datos:** el nombre de la obra extraordinaria, el número de anexo y la fecha son celdas por completar. Contacto y firmante no van.

**Por confirmar con Ángel:** el punto 3 agrega esos tres textos a la lectura del contrato. La solicitud está en [Leer el contrato en Excel](../../adicionales/issues/03-leer-contrato-excel.md). Si no alcanza, salen "Por completar" y la demo funciona igual.
