# Frontend

Pantalla de carga y revisión del agente de adicionales. React, Vite y TypeScript.

```bash
npm ci
npm run dev     # http://localhost:5173
npm run build   # revisa tipos y compila
npm run lint
```

## Modo ejemplo y servidor

Sin configuración, la pantalla usa el caso ficticio de pintura (`src/ejemplo.ts`) y no necesita backend.

Para usar el backend, copia `.env.example` a `.env`, define `VITE_API_URL` (por ejemplo, `http://localhost:8000`) y reinicia `npm run dev`. El backend debe permitir CORS desde `http://localhost:5173`.

Para probar, carga `../data/sample/contrato-pintura.xlsx` y pega el texto de `../data/sample/peticion-cambio.txt`.
