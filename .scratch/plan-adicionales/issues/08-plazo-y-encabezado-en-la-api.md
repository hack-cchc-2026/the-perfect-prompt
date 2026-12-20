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

La API no cambia. El plazo y el encabezado se completan en celdas del Excel descargado. Lo resolvió [Ajustar la API al anexo](10-ajustar-la-api-al-anexo.md).
