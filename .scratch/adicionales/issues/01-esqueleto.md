# Esqueleto con un análisis de ejemplo

Status: ready-for-agent
Prioridad: P0
Responsable propuesto: Dev A
Blocked by: decisión "Acordar el contrato de la API"

El frontend puede cargar documentos y recibir un análisis fijo con el JSON acordado.

- [x] `.gitignore` cubre `.env`; existe `.env.example`.
- [ ] FastAPI con los modelos Pydantic del contrato de la API, con los cambios de [Ajustar la API al anexo](../../plan-adicionales/issues/10-ajustar-la-api-al-anexo.md), y `POST /analisis` y `GET /analisis/{id}`, en su propio archivo de rutas.
- [x] `Partida` y `TrabajoExtraido` están en `domain/modelos.py`; es lo primero que llega a `main`.
- [ ] `POST /analisis` devuelve un ID y `GET /analisis/{id}` entrega un ejemplo con trabajos del caso de la spec: precio del contrato, precio convenido y requiere revisión. "Ya cubierto" no aparece en la demo; lo prueban las reglas (04).
- [x] `guardar` y `cargar` dejan cada análisis como JSON en SQLite; un test comprueba que sobrevive a un reinicio.
- [x] `.gitignore` cubre el archivo de SQLite.
- [ ] Un test comprueba que el ejemplo cumple el esquema.
- [x] El README explica cómo instalar, correr y probar.

## Revisión del 19-12-2026

Falta:

- Un test que compruebe las rutas y que el ejemplo cumple el esquema.
- `GET /analisis/{id}` devuelve los totales fijos en 0; debe usar `resumir`.
- La baranda (3.11.1) vale $0 en `app/demo.py` y `app/adaptador_demo.py` le borra el monto. Vale $140.000 y el adaptador se elimina.
- Las cantidades del contrato de ejemplo son inventadas; las del presupuesto de la demo son otras.
