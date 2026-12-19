# Repartir el backend entre dos

Type: grilling
Label: wayfinder:grilling
Status: closed
Assignee: uteau
Blocked by: 01

## Question

¿Qué parte del backend toma quien termina el frontend?

Propuesta, con un corte que evita editar los mismos archivos:

- **Dev A:** `ingest/` y `agent/`. Lee los documentos y llama al modelo. Entrega trabajos extraídos y calzados, sin montos.
- **Dev B:** `frontend/` y luego `domain/` y `output/`. Reglas, cálculo, solicitud y registro. No llama al modelo.
- **`app/`:** la arma Dev A en el ticket del esqueleto; después cada uno agrega sus endpoints.

Por cerrar: si el frontend se demora, ¿Dev A toma también el cálculo? Propuesta: sí, porque sin cálculo no hay P0.

## Resolución

Dev A es Ángel y Dev B es uteau.

| | Dev A | Dev B |
|---|---|---|
| Módulos | `ingest/`, `agent/` | `frontend/`, `domain/`, `output/` |
| Endpoints | `POST /analisis` y `GET /analisis/{id}` | `PATCH` de trabajos y `GET /analisis/{id}/solicitud` |
| Clasificación | Entrega partida propuesta, cantidad, si es total o adicional, motivo, citas y dudas | Asigna las cuatro clases en `domain/` |

- **`app/`:** Dev A arma el esqueleto. Cada uno tiene su propio archivo de rutas.
- **Tipos compartidos:** Dev A crea `Partida` y `TrabajoExtraido` en `domain/modelos.py` durante el esqueleto, y es lo primero que llega a `main`. Después, todo cambio se avisa antes.
- **Guardado en P0:** SQLite, con cada análisis como JSON. Dev A crea `guardar` y `cargar` en el esqueleto; Dev B los usa. Se descartó la memoria porque cada reinicio del servidor borraría los análisis.
- **Guardado en P1:** base de datos en la nube. Falta elegirla: ver [Elegir la base de datos en la nube](07-base-de-datos-en-la-nube.md).
- **Si el frontend se demora:** el reparto no cambia. Las reglas y el cálculo siguen siendo de Dev B.
