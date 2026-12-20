# Ajustar la API al anexo

Type: grilling
Label: wayfinder:grilling
Status: open
Blocked by: 09

## Question

¿Qué cambia en lo acordado en [Acordar el contrato de la API](01-acordar-el-contrato-de-la-api.md)? Participan ambos desarrolladores.

Propuesta, con el menor cambio posible:

1. **Rutas y clases:** quedan iguales. En pantalla, `cantidad_extra` se lee "Precio del contrato" y `partida_nueva`, "Precio convenido".
2. **Trabajo:** se agrega `capitulo`.
3. **Análisis:** se agregan `costo_directo`, `gastos_generales`, `utilidades`, `iva` y `total`. `total_adicionales` sigue siendo el total neto.
4. **`TrabajoExtraido`:** necesita `capitulo`, `tipo_cantidad` (`total`, `adicional`, `ambigua`) y `dudas` (lista de textos).
5. **Lectura del contrato:** entrega las partidas, el total neto del contrato y, si los encuentra, mandante, proyecto y dirección.
6. **Guardado:** se guarda un `Registro` por trabajo, no el resultado. `GET` lo calcula con `calcular` y `resumir`, de `domain/reglas.py`.
7. **Solicitud:** `GET /analisis/{id}/solicitud` entrega un `.xlsx`.
8. **Carga:** `POST /analisis` recibe `contrato` (`.xlsx`), `peticion` (texto) o `peticion_archivo` (`.pdf`), y `especificaciones` (`.pdf`, opcional). Sin petición, o con las dos formas a la vez, responde con un error claro.
9. **Citas:** se agrega `pagina`, nula si el documento no es PDF.
10. **Plazo y encabezado:** ya resuelto, sin cambiar la API: ver [Agregar el plazo y el encabezado a la API](08-plazo-y-encabezado-en-la-api.md).
