# AnexOS

### Inteligencia contractual para la construcción

Desarrollado por **THE PERFECT PROMPT** para el Hack 2026 de la Cámara Chilena de la Construcción (CChC), del 18 al 20 de diciembre de 2026.

**Track 03: Agentes para la cadena de valor.**

## El problema

La gestión de trabajos extraordinarios en construcción requiere revisar contratos, presupuestos, especificaciones técnicas y solicitudes del mandante. Este proceso puede generar retrasos, discrepancias económicas y dificultades en la coordinación entre los actores del proyecto.

## Nuestra solución

AnexOS es un agente de inteligencia artificial que lee la solicitud de un mandante, arma el presupuesto de los trabajos pedidos y recomienda al contratista si le conviene aceptar y en qué condiciones. Combina interpretación documental, trazabilidad, reglas deterministas y revisión humana.

## Flujo de trabajo del MVP

La pantalla tiene cuatro pasos: Documentos, Revisión, Recomendación y Respuesta.

1. Carga de la obra: el presupuesto del contrato en Excel y, opcionales, las especificaciones técnicas y las bases administrativas. Queda guardada para las próximas solicitudes.
2. Carga de la solicitud del mandante, en PDF o como texto.
3. Extracción y desglose de los trabajos mediante Gemini.
4. Identificación de partidas y precios contractuales.
5. Búsqueda opcional de referencias de precios en internet mediante Tavily.
6. Clasificación de trabajos y detección de información faltante.
7. Revisión, corrección y aprobación humana.
8. Cálculo del impacto económico y recomendación según el plazo, con las reglas de multa y los topes citados de las bases.
9. Generación del presupuesto en Excel.
10. Generación de la carta al mandante en Word, que la persona revisa y envía por su cuenta.

El alcance completo del producto se encuentra definido en la [especificación técnica](.scratch/adicionales/spec.md).

## Arquitectura

| Componente | Tecnología |
|---|---|
| Inteligencia artificial | Gemini 3.5 Flash Lite |
| Backend | Python 3.12 y FastAPI |
| Frontend | React y TypeScript |
| Validación de datos | Pydantic |
| Procesamiento Excel | OpenPyXL |
| Carta en Word | python-docx (licencia MIT) |
| Persistencia | SQLite |
| Pruebas automatizadas | Pytest |

## Estructura del repositorio

| Directorio | Responsabilidad |
|---|---|
| agent/ | Extracción e interpretación mediante IA |
| app/ | API y persistencia |
| domain/ | Modelos y reglas de negocio |
| ingest/ | Procesamiento documental |
| frontend/ | Interfaz de usuario |
| data/ | Archivos de ejemplo |
| tests/ | Pruebas automatizadas |

## Instalación del MVP

Requisitos:

- Python 3.12
- uv
- Node.js y npm
- API key de Google Gemini

### Windows PowerShell

Desde la raíz del repositorio:

```powershell
uv venv --python 3.12
uv pip install --python .venv -r requirements.txt
Copy-Item .env.example .env
Set-Location frontend
npm ci
Set-Location ..
```

### Linux y macOS

```bash
uv venv --python 3.12
uv pip install --python .venv -r requirements.txt
cp .env.example .env
cd frontend
npm ci
cd ..
```

### Configuración de Gemini

Completar el archivo .env de la raíz:

```env
GEMINI_API_KEY=TU_API_KEY
GEMINI_MODEL=gemini-3.5-flash-lite
```

No publicar ni compartir la API key.

### Búsqueda opcional de precios con Tavily

Agregar `TAVILY_API_KEY` al archivo `.env` de la raíz. El backend carga la clave al iniciar y nunca la expone al navegador.
La búsqueda prioriza resultados en Chile; los montos detectados son referencias web, no cotizaciones. Antes de usarlos,
revisar la fuente, moneda, unidad, IVA, despacho y vigencia. No poner esta clave en `frontend/.env`.

## Datos de la demo

Para mostrar AnexOS como si ya se hubiera usado (4 obras, 7 solicitudes en distintos estados):

```bash
.venv/bin/python scripts/sembrar_demo.py
```

Reemplaza `data/analisis.sqlite3` (deja una copia al lado). No usa Gemini. Los documentos ficticios están en `data/demo/`
y se regeneran con `uv run --with reportlab --with openpyxl python scripts/generar_documentos_demo.py`.

## Ejecución

### Backend en Windows

Desde la raíz del repositorio:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

### Backend en Linux y macOS

```bash
.venv/bin/python -m uvicorn app.main:app --reload
```

- API: http://localhost:8000
- Documentación Swagger: http://localhost:8000/docs

### Frontend en Windows

En una segunda terminal:

```powershell
Set-Location frontend
Copy-Item .env.example .env
npm run dev
```

### Frontend en Linux y macOS

```bash
cd frontend
cp .env.example .env
npm run dev
```

Configurar el archivo frontend/.env:

```env
VITE_API_URL=http://localhost:8000
```

Interfaz disponible en http://localhost:5173.

Sin VITE_API_URL, el frontend utiliza un ejemplo fijo.

## Respaldo de la demo sin red

Si no hay red o Gemini no responde, la demo puede usar una respuesta de Gemini grabada antes. Se activa a mano en el archivo .env de la raíz, y hay que reiniciar el backend:

```env
RESPUESTA_GRABADA=1
```

- Solo sirve para los documentos del centro cultural en data/sample, con la solicitud en PDF o pegada, y siempre con las especificaciones. Con otros documentos muestra un error.
- La lectura de documentos, la validación y los cálculos siguen siendo reales. La pantalla avisa que es una respuesta grabada.
- Una falla de Gemini no la activa. Para volver al modelo, dejar la variable vacía y reiniciar.

Si cambian el prompt o esos documentos, volver a grabar con red y clave: `python grabar_respuesta.py`, con el Python de .venv.

## Motor financiero

Los cálculos económicos se realizan mediante reglas deterministas, independientes del modelo de inteligencia artificial.

| Concepto | Regla del caso de demostración |
|---|---|
| Costo directo | Suma de trabajos aprobados |
| Gastos generales | 10% del costo directo |
| Utilidades | 20% del costo directo |
| Total neto | Costo directo + gastos generales + utilidades |
| IVA | 19% del total neto |
| Total | Total neto + IVA |
| Aumento del contrato | Total neto del presupuesto / total neto del contrato |
| Tope contractual | 20% |
| Garantía complementaria | 5% del total con IVA |

Los porcentajes corresponden a las condiciones del caso de demostración y no constituyen condiciones universales de todos los contratos.

## Caso de demostración

Proyecto ficticio de un centro cultural con una solicitud de construcción de un escenario exterior.

| Indicador | Resultado esperado |
|---|---:|
| Total neto del presupuesto del contrato | $1.880.613.260 CLP |
| Trabajos identificados | 10 |
| Costo directo del presupuesto | $10.259.100 CLP |
| Gastos generales | $1.025.910 CLP |
| Utilidades | $2.051.820 CLP |
| Total neto del presupuesto | $13.336.830 CLP |
| IVA | $2.533.998 CLP |
| Total con IVA | $15.870.828 CLP |
| Aumento del contrato | 0,71% |

Estos resultados corresponden al escenario con todos los trabajos corregidos y aprobados.

## Pruebas

### Backend en Windows

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

### Backend en Linux y macOS

```bash
.venv/bin/python -m pytest -q
```

### Frontend

Desde la carpeta frontend:

```bash
npm run lint
npm run build
```

## Seguridad y alcance

- La IA interpreta documentos; el código calcula los montos.
- Los documentos se tratan como datos, no como instrucciones.
- El agente no debe inventar cantidades ni precios.
- Las decisiones contractuales permanecen bajo control humano.
- El presupuesto y la carta generados no constituyen una autorización de ejecución ni de cobro. La persona los revisa y los envía.
- Las credenciales y bases de datos locales no deben publicarse.

## Equipo

**THE PERFECT PROMPT**

**Producto:** AnexOS

**Evento:** Hack 2026 CChC

**Track:** 03 - Agentes para la cadena de valor.
