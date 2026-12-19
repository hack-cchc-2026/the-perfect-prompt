# Acordar el contrato de la API

Type: grilling
Label: wayfinder:grilling
Status: closed

## Question

¿Qué endpoints y qué JSON comparten el backend y el frontend? Participan ambos desarrolladores. Es la primera decisión: permite avanzar en paralelo.

Propuesta para discutir:

- `POST /analisis`: formulario con `contrato` (archivo) y `peticion` (texto). Devuelve el análisis completo.
- `GET /analisis/{id}`: devuelve el mismo análisis.
- `PATCH /analisis/{id}/trabajos/{trabajo_id}`: `{decision, partida, cantidad, precio_unitario}`. Devuelve el análisis recalculado.
- `GET /analisis/{id}/solicitud`: descarga el documento.
- P1: `PATCH /analisis/{id}/trabajos/{trabajo_id}/estado` con `{estado, documento_numero, documento_fecha}`.

Cada trabajo lleva: `id`, `descripcion`, `clase` (`ya_cubierto`, `cantidad_extra`, `partida_nueva`, `requiere_revision`), `motivo`, `partida` o nulo, `cantidad_pedida`, `cantidad_extra`, `unidad`, `precio_unitario`, `monto`, `citas` (`documento`, `fragmento`), `faltantes`, `decision` (`pendiente`, `aprobada`, `descartada`) y `estado`.

Por cerrar:

1. ¿El análisis responde en la misma llamada o se consulta hasta que termine?
R: El análisis será asíncrono. El endpoint POST /analisis devolverá un ID y el frontend consultará GET /analisis/{id} cada dos segundos hasta que finalice el procesamiento. Esto evita bloquear la interfaz mientras trabajan los agentes de IA.
2. "Se piden 100 m²" puede ser el total o lo que se agrega. Propuesta: el modelo indica cuál es, con la cita, y si no está claro el trabajo queda en `requiere_revision`.
R: Se acepta la propuesta. El modelo deberá distinguir si la cantidad solicitada corresponde al total o a una cantidad adicional, respaldando su interpretación con una cita documental. Si existe ambigüedad, el trabajo quedará clasificado como requiere_revision y requerirá validación humana antes de su aprobación.
3. ¿Los montos son netos, sin IVA? Propuesta: sí, en pesos enteros y con la palabra "neto" en pantalla y en la solicitud.
R: Sí. Todos los montos serán netos, sin IVA, expresados en pesos chilenos (CLP) enteros. Se deberá indicar explícitamente la palabra «neto» tanto en el frontend como en la solicitud generada.
4. ¿El porcentaje se calcula sobre el total del contrato? Propuesta: sí, solo con trabajos aprobados.
5. Sí. El porcentaje se calculará sobre el monto neto del contrato original, considerando exclusivamente el monto adicional de los trabajos aprobados. Los trabajos pendientes y descartados quedarán excluidos. El cálculo será responsabilidad del backend.

## Resolución

Quedan los endpoints y los campos de la propuesta, con estos ajustes según las respuestas de arriba:

- **Análisis asíncrono:** `POST /analisis` devuelve un ID, no el análisis completo. El frontend consulta `GET /analisis/{id}` cada dos segundos hasta que termine.
- **Cantidad pedida:** el modelo indica si es el total o lo que se agrega, con cita. Si es ambigua, el trabajo queda en `requiere_revision`.
- **Montos:** netos, sin IVA, en pesos enteros y con la palabra "neto" en pantalla y en la solicitud.
- **Porcentaje:** lo calcula el backend sobre el monto neto del contrato original, solo con trabajos aprobados.

`GET /analisis/{id}` devuelve:

```json
{
  "id": "a1",
  "estado": "procesando | listo | error",
  "error": null,
  "total_contrato": 5000000,
  "total_adicionales": 750000,
  "porcentaje": 15.0,
  "trabajos": []
}
```

- En `procesando`, `trabajos` va vacío y los totales y el porcentaje van nulos.
- En `error`, el campo `error` trae el mensaje que se muestra en pantalla.
- El `estado` del análisis es distinto del `estado` de cada trabajo, que es el seguimiento de P1.
