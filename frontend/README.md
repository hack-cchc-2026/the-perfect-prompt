# Frontend

Pantalla de carga y revisión del agente de anexos de contrato. React, Vite y TypeScript.

```bash
npm ci
npm run dev     # http://localhost:5173
npm run build   # revisa tipos y compila
npm run lint
```

## Modo ejemplo y servidor

Sin configuración, la pantalla usa el caso ficticio del escenario exterior (`src/ejemplo.ts`) y no necesita backend.

Para usar el backend, copia `.env.example` a `.env`, define `VITE_API_URL` (por ejemplo, `http://localhost:8000`) y reinicia `npm run dev`. El backend debe permitir CORS desde `http://localhost:5173`.

Para probar, carga estos archivos de `../data/sample/`:

- Presupuesto del contrato: `presupuesto-centro-cultural.xlsx`
- Petición: `peticion-escenario-rapida.pdf` (demo rápida: solo faltan 2 precios; la versión larga es `peticion-escenario.pdf`)
- Especificaciones técnicas, opcionales: `especificaciones-centro-cultural.pdf`

En modo ejemplo la pantalla pide los archivos, pero no los lee.
