# Esqueleto con un análisis de ejemplo

Status: ready-for-agent
Prioridad: P0
Responsable propuesto: Dev A
Blocked by: decisión "Acordar el contrato de la API"

El frontend puede cargar documentos y recibir un análisis fijo con el JSON acordado.

- [ ] `.gitignore` cubre `.env`; existe `.env.example`.
- [ ] FastAPI con los modelos Pydantic del contrato de la API y los endpoints de P0.
- [ ] `POST /analisis` devuelve un ejemplo con las cuatro clases.
- [ ] Un test comprueba que el ejemplo cumple el esquema.
- [ ] El README explica cómo instalar, correr y probar.
