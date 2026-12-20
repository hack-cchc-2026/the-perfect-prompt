# THE PERFECT PROMPT

Repositorio del equipo **THE PERFECT PROMPT** en el Hack 2026 CChC (18 al 20 de diciembre de 2026).

**Track:** Agentes para la cadena de valor

Agente que convierte el cambio que pide el mandante en el presupuesto del anexo de contrato. Qué hace y qué no: [spec](.scratch/adicionales/spec.md).

## Instalar

Requiere Python 3.12, [uv](https://docs.astral.sh/uv/) y Node.js. Desde la raíz del repo:

```bash
uv venv --python 3.12
uv pip install --python .venv -r requirements.txt
cp .env.example .env            # completa GEMINI_API_KEY
cd frontend && npm ci
```

## Correr

Backend, desde la raíz, en http://localhost:8000 (documentación de la API en `/docs`):

```bash
.venv/bin/python -m uvicorn app.main:app --reload
```

Pantalla, desde `frontend/`, en http://localhost:5173:

```bash
cp .env.example .env            # VITE_API_URL=http://localhost:8000
npm run dev
```

Sin `VITE_API_URL`, la pantalla usa un ejemplo fijo y no necesita backend.

## Probar

```bash
.venv/bin/python -m pytest      # desde la raíz
npm run lint && npm run build   # desde frontend/
```
