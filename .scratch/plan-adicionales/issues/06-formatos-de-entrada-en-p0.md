# Decidir si el PDF entra en P0

Type: grilling
Label: wayfinder:grilling
Status: closed
Assignee: uteau
Blocked by: 03

## Question

Con los documentos conseguidos a la vista, ¿la demo necesita leer el contrato en PDF?

Hoy el PDF está en P1. Si el mejor contrato real es un PDF con texto, "Leer contrato y petición en PDF" pasa a P0. Si es un escaneo, la propuesta es transcribir las partidas a Excel, decirlo en la demo y no construir reconocimiento de texto.

## Resolución

El PDF se queda en P1. La demo corre completa con el contrato en Excel y la petición en texto pegado.

- **Por qué:** los PDF de la licitación tienen texto, pero no partidas con precio. Solo sirvieron de referencia para armar el caso.
- **Costo asumido:** si P1 no alcanza, la demo no muestra lectura de PDF.
- **Escaneados:** sin reconocimiento de texto; muestran un error claro.
- **Otros formatos en P0:** la pantalla solo deja elegir `.xlsx` y el backend rechaza lo demás con este mensaje: "Por ahora solo leemos contratos en Excel (.xlsx). Si lo tienes en PDF, copia las partidas a una planilla". Al sumar el PDF se actualizan el filtro y el mensaje.
