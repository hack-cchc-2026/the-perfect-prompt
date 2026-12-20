# Ajustar la API al anexo

Type: grilling
Label: wayfinder:grilling
Status: closed
Assignee: uteau
Blocked by: 09

## Question

¿Qué cambia en lo acordado en [Acordar el contrato de la API](01-acordar-el-contrato-de-la-api.md)? Participan ambos desarrolladores.

Propuesta, con el menor cambio posible:

1. **Rutas y clases:** quedan iguales. En pantalla, `cantidad_extra` se lee "Precio del contrato" y `partida_nueva`, "Precio convenido".
2. **Trabajo:** se agrega `capitulo`.
3. **Análisis:** se agregan `costo_directo`, `gastos_generales`, `utilidades`, `iva` y `total`. `total_adicionales` sigue siendo el total neto.
4. **`TrabajoExtraido`:** necesita `capitulo`, `tipo_cantidad` (`total`, `adicional`, `ambigua`) y `dudas` (lista de textos).
5. **Lectura del contrato:** entrega las partidas y el total neto del contrato.
6. **Guardado:** se guarda un `Registro` por trabajo, no el resultado. `GET` lo calcula con `calcular` y `resumir`, de `domain/reglas.py`.
7. **Solicitud:** `GET /analisis/{id}/solicitud` entrega un `.xlsx`.
8. **Carga:** `POST /analisis` recibe `contrato` (`.xlsx`), `peticion` (texto) o `peticion_archivo` (`.pdf`), y `especificaciones` (`.pdf`, opcional). Sin petición, o con las dos formas a la vez, responde con un error claro.
9. **Citas:** se agrega `pagina`, nula si el documento no es PDF.
10. **Plazo y encabezado:** se completan en el Excel, sin cambiar la API. Esto resuelve [Agregar el plazo y el encabezado a la API](08-plazo-y-encabezado-en-la-api.md).

## Resolución

Lo decidió uteau el 19-12-2026; falta avisarle a Ángel. Se acepta la propuesta completa, con un cambio en el punto 4: cada duda lleva un tipo.

`dudas` es una lista de objetos, no de textos:

```json
{"tipo": "calce", "texto": "El contrato tiene hormigón G-30 y la petición pide G-25."}
```

| Tipo | Cuándo lo marca `agent/` | Cómo la resuelve la persona en el `PATCH` |
|---|---|---|
| `calce` | El ítem es parecido, pero no equivalente | Envía `partida`: la misma para confirmar, otra para cambiar o nula si es precio convenido |
| `cantidad` | Disminución de trabajo u otra duda sobre la cantidad | Envía `cantidad` |
| `cita` | El fragmento citado no está en el documento | Envía `cantidad`, como hoy, después de revisar el documento |

- Resolver una duda no borra las de otro tipo, salvo que `cantidad` resuelve también las de `cita`.
- Enviar `cantidad` ya no resuelve una duda de `calce`.
- Una cantidad ambigua se sigue indicando en `tipo_cantidad`, sin repetirla en `dudas`.
- La respuesta de la API no cambia: las dudas se siguen leyendo en `motivo`.
- Al punto 5 se suman mandante, proyecto y dirección, y el punto 10 queda como dice [Agregar el plazo y el encabezado a la API](08-plazo-y-encabezado-en-la-api.md).
