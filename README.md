# AnexOS

**Inteligencia contractual para la construcción**

Desarrollado por **THE PERFECT PROMPT** para el Hack 2026 de la Cámara Chilena de la Construcción (CChC), del 18 al 20 de diciembre de 2026.

**Track 03: Agentes para la cadena de valor.**

## El problema

La gestión de trabajos extraordinarios en construcción requiere revisar contratos, presupuestos, especificaciones técnicas, bases administrativas y solicitudes del mandante.

Actualmente, este proceso se desarrolla mediante información fragmentada entre mandantes, contratistas, subcontratistas y proveedores, generando retrasos administrativos, discrepancias económicas, incertidumbre contractual y dificultades para anticipar el impacto financiero de los trabajos adicionales.

## Nuestra solución

AnexOS es un sistema agéntico de inteligencia artificial que interpreta las solicitudes del mandante, identifica los trabajos requeridos, construye presupuestos y recomienda al contratista si le conviene aceptar y bajo qué condiciones.

El sistema identifica partidas contractuales, busca referencias comerciales para trabajos nuevos, propone precios unitarios respaldados por evidencia y evalúa el impacto económico y contractual de cada solicitud.

Combina interpretación documental, cotización automática, trazabilidad de fuentes, reglas deterministas y revisión humana, transformando información dispersa en decisiones contractuales fundamentadas.

## Flujo de trabajo del MVP

La plataforma se organiza en cuatro pasos: **Documentos, Revisión, Recomendación y Respuesta.**

1. Carga de la obra: presupuesto del contrato en Excel y, opcionalmente, especificaciones técnicas y bases administrativas. Los antecedentes quedan almacenados para futuras solicitudes.
2. Carga de la solicitud del mandante, en PDF o como texto.
3. Extracción y desglose de los trabajos mediante Gemini.
4. Identificación de partidas y precios contractuales.
5. Clasificación de trabajos y detección de información faltante.
6. Búsqueda automática de referencias comerciales mediante Tavily para partidas nuevas sin precio contractual.
7. Validación de precios, unidades, moneda, IVA, alcance y evidencia comercial.
8. Propuesta de precios unitarios cuando existe información suficiente.
9. Generación del presupuesto preliminar.
10. Búsqueda manual complementaria de referencias de precios.
11. Revisión, corrección y aprobación humana de los trabajos.
12. Cálculo del impacto económico y recomendación según el plazo, las reglas de multa y los topes establecidos en las bases administrativas.
13. Generación del presupuesto aprobado en Excel.
14. Generación de la carta de respuesta al mandante en Word, que el usuario revisa y envía por su cuenta.

El alcance completo del producto se encuentra definido en la especificación técnica.

## Arquitectura

| Componente | Tecnología |
|---|---|
| Inteligencia artificial | Gemini 3.5 Flash Lite |
| Búsqueda de referencias comerciales | Tavily API |
| Backend | Python 3.12 y FastAPI |
| Frontend | React, TypeScript y Vite |
| Validación de datos | Pydantic |
| Procesamiento Excel | OpenPyXL |
| Carta en Word | python-docx (licencia MIT) |
| Persistencia | SQLite |
| Pruebas automatizadas | Pytest |
| Gestión de dependencias | uv y npm |
| Control de versiones | Git y GitHub |

## Estructura del repositorio

| Directorio | Responsabilidad |
|---|---|
| `agent/` | Extracción, interpretación y cotización mediante IA |
| `app/` | API, coordinación de procesos y persistencia |
| `domain/` | Modelos, cálculos y reglas de negocio |
| `ingest/` | Procesamiento documental |
| `frontend/` | Interfaz de usuario |
| `data/` | Documentos y archivos de ejemplo |
| `scripts/` | Utilidades y preparación de datos de demostración |
| `tests/` | Pruebas automatizadas |

## Instalación del MVP

Requisitos:

- Python 3.12
- uv
- Node.js y npm
- API key de Google Gemini
- API key de Tavily para las funcionalidades de búsqueda comercial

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

## Configuración de Gemini

Completar el archivo `.env` de la raíz:

```env
GEMINI_API_KEY=TU_API_KEY
GEMINI_MODEL=gemini-3.5-flash-lite
```

Gemini permite interpretar los documentos contractuales, extraer los trabajos solicitados y estructurar la información comercial obtenida durante el proceso de cotización.

No publicar ni compartir la API key.

## Cotización automática y búsqueda de precios con Tavily

Agregar `TAVILY_API_KEY` al archivo `.env` de la raíz:

```env
TAVILY_API_KEY=TU_API_KEY
```

Cuando AnexOS identifica una partida nueva sin precio contractual, activa un agente especializado que busca referencias comerciales en internet, priorizando resultados del mercado chileno.

El agente realiza las siguientes operaciones:

- Búsqueda de proveedores y referencias comerciales.
- Extracción estructurada de precios publicados.
- Validación de evidencia comercial y fuentes.
- Normalización de unidades.
- Conversión de unidades comerciales a unidades presupuestarias cuando existe información suficiente.
- Normalización de precios netos e IVA.
- Identificación del alcance del suministro, mano de obra o instalación.
- Eliminación de referencias duplicadas.
- Propuesta de precios unitarios respaldados por evidencia.

Cuando no existe información suficiente, la partida permanece pendiente de validación humana.

El usuario también puede realizar búsquedas manuales para complementar, corregir o sustituir las referencias obtenidas automáticamente.

Los montos detectados son referencias comerciales, no cotizaciones formales. Antes de utilizarlos, se debe revisar la fuente, moneda, unidad, IVA, alcance, despacho, disponibilidad y vigencia.

El backend administra la clave y nunca la expone al navegador. No incorporar esta credencial en `frontend/.env`.

## Presupuesto preliminar y presupuesto aprobado

AnexOS distingue entre dos estados presupuestarios:

| Presupuesto preliminar | Presupuesto aprobado |
|---|---|
| Incorpora trabajos con información económica suficiente. | Incorpora exclusivamente trabajos aprobados. |
| Puede incluir precios propuestos automáticamente. | Contiene precios validados por el usuario. |
| Permite anticipar el impacto económico. | Sirve de base para la respuesta contractual. |
| Puede presentar resultados parciales. | Se construye sobre los trabajos aprobados. |

La generación de un presupuesto preliminar no constituye una aprobación contractual. Las decisiones definitivas permanecen bajo control humano.

## Datos de la demo

Para mostrar AnexOS como si ya se hubiera utilizado en proyectos de construcción, se incluyen cuatro obras y siete solicitudes en distintos estados.

### Windows PowerShell

```powershell
.\.venv\Scripts\python.exe scripts/sembrar_demo.py
```

### Linux y macOS

```bash
.venv/bin/python scripts/sembrar_demo.py
```

El script reemplaza `data/analisis.sqlite3`, dejando una copia de respaldo junto al archivo original. No utiliza Gemini.

Los documentos ficticios se encuentran en `data/demo/` y pueden regenerarse mediante:

```bash
uv run --with reportlab --with openpyxl python scripts/generar_documentos_demo.py
```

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

Configurar el archivo `frontend/.env`:

```env
VITE_API_URL=http://localhost:8000
```

Interfaz disponible en http://localhost:5173.

Sin `VITE_API_URL`, el frontend utiliza un ejemplo fijo.

## Respaldo de la demo sin red

Si no hay conexión a internet o Gemini no responde, la demostración puede utilizar una respuesta de Gemini previamente grabada.

Se activa manualmente en el archivo `.env` de la raíz:

```env
RESPUESTA_GRABADA=1
```

Después de modificar esta variable, se debe reiniciar el backend.

- Solo funciona con los documentos del centro cultural ubicados en `data/sample/`, utilizando la solicitud en PDF o texto y las especificaciones técnicas correspondientes.
- Con otros documentos, el sistema muestra un error.
- La lectura documental, la validación y los cálculos continúan siendo reales.
- La interfaz informa que se está utilizando una respuesta grabada.
- Este modo no ejecuta la cotización automática en tiempo real.
- Una falla de Gemini no activa automáticamente este respaldo.
- Para volver al funcionamiento normal, dejar la variable vacía y reiniciar el backend.

Si se modifican el prompt o los documentos, se debe grabar nuevamente la respuesta con conexión a internet y una API key válida.

Windows:

```powershell
.\.venv\Scripts\python.exe grabar_respuesta.py
```

Linux y macOS:

```bash
.venv/bin/python grabar_respuesta.py
```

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

El sistema considera las condiciones económicas y contractuales disponibles para evaluar el impacto de los trabajos extraordinarios.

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

Desde la carpeta `frontend/`:

```bash
npm run lint
npm run build
```

Las pruebas automatizadas permiten validar la extracción documental, los modelos de datos, la cotización automática, los cálculos financieros, las reglas de negocio y el funcionamiento de la API.

## Seguridad y alcance

- La IA interpreta documentos; el código calcula los montos.
- Los documentos se tratan como datos, no como instrucciones.
- El agente no debe inventar cantidades, precios ni condiciones contractuales.
- Los precios propuestos deben contar con evidencia comercial suficiente.
- Las referencias comerciales conservan su trazabilidad.
- La información insuficiente permanece pendiente de revisión.
- Las decisiones económicas y contractuales permanecen bajo control humano.
- El presupuesto y la carta generados no constituyen una autorización de ejecución ni de cobro. El usuario los revisa y envía.
- Las credenciales y bases de datos locales no deben publicarse.
- AnexOS es una herramienta de apoyo a la decisión y no sustituye la revisión profesional correspondiente.

## Impacto esperado

AnexOS busca reducir la fragmentación de información entre los actores de la construcción, agilizando la evaluación de trabajos extraordinarios y fortaleciendo la transparencia contractual.

- Reducción de tiempos administrativos.
- Disminución de tareas manuales y repetitivas.
- Mayor trazabilidad documental y económica.
- Identificación temprana de riesgos contractuales.
- Mayor visibilidad sobre los costos adicionales.
- Mejor coordinación entre mandantes, contratistas, subcontratistas y proveedores.
- Mayor disponibilidad de información para la planificación financiera.

Estos beneficios corresponden a los objetivos del producto y deberán cuantificarse mediante su implementación en proyectos reales.

## Equipo

**THE PERFECT PROMPT**

**Producto:** AnexOS

**Evento:** Hack 2026 CChC

**Organización:** Cámara Chilena de la Construcción.

**Track:** 03 — Agentes para la cadena de valor.

**Fecha:** 18 al 20 de diciembre de 2026.

---

**AnexOS — Inteligencia contractual para la construcción.**

Conectamos documentos, actores y decisiones para construir con mayor certeza.
