# Nexo Obra | THE PERFECT PROMPT

Repositorio del equipo **THE PERFECT PROMPT** en el Hack 2026 CChC (18 al 20 de diciembre de 2026).

**Track:** 03 - Agentes para la cadena de valor.

## Descripción

Nexo Obra es una solución basada en inteligencia artificial para apoyar la gestión de cambios contractuales en proyectos de construcción.

Su objetivo es transformar las solicitudes de trabajos extraordinarios del mandante en presupuestos de anexos contractuales, facilitando la identificación de partidas, la revisión de precios y el cálculo de los impactos económicos.

La solución combina inteligencia artificial para interpretar documentos con reglas deterministas para validar y calcular los montos. La aprobación final permanece bajo control humano.

## Arquitectura

| Directorio | Responsabilidad |
|---|---|
| app/ | API REST, esquemas y persistencia |
| agent/ | Integración con Gemini, prompts y extracción |
| ingest/ | Lectura y procesamiento de documentos |
| domain/ | Modelos, clasificación y reglas financieras |
| frontend/ | Interfaz de usuario |
| data/ | Datos locales y archivos de ejemplo |
| tests/ | Pruebas automatizadas |
| .scratch/ | Especificaciones y planificación del desarrollo |

## Tecnologías

- Python 3.12
- FastAPI
- Uvicorn
- Pydantic
- Google Gemini 3.5 Flash Lite
- SQLite
- OpenPyXL
- React y TypeScript
- Pytest

## Instalación del backend

### 1. Clonar el repositorio

```bash
git clone https://github.com/hack-cchc-2026/the-perfect-prompt.git
cd the-perfect-prompt
```

Para revisar la versión de desarrollo del backend:

```bash
git switch feature/backend
```

### 2. Crear un entorno virtual

En Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

En Linux o macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Instalar las dependencias

```bash
python -m pip install -r requirements.txt
python -m pip check
```

### 4. Configurar las variables de entorno

En Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

En Linux o macOS:

```bash
cp .env.example .env
```

Completar el archivo .env:

```env
GEMINI_API_KEY=TU_API_KEY
GEMINI_MODEL=gemini-3.5-flash-lite
```

La clave de Gemini es necesaria para ejecutar las funciones que utilizan inteligencia artificial. El análisis fijo de demostración no consume tokens.

Nunca publicar el archivo .env ni compartir credenciales.

### 5. Ejecutar el backend

```bash
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Direcciones disponibles:

- API: http://127.0.0.1:8000
- Swagger: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- Health check: http://127.0.0.1:8000/health

## Frontend

Consultar las instrucciones específicas de instalación y ejecución en [frontend/README.md](frontend/README.md).

## Endpoints del backend

| Método | Ruta | Descripción |
|---|---|---|
| GET | / | Información del servicio |
| GET | /health | Comprobación del estado del servicio |
| POST | /analisis | Crea un análisis y devuelve su identificador |
| GET | /analisis/{id} | Consulta el análisis y sus resultados |

### Creación de un análisis

El endpoint POST /analisis recibe datos multipart/form-data.

| Campo | Tipo | Requisito |
|---|---|---|
| contrato | Archivo XLSX | Obligatorio |
| peticion | Texto | Alternativo a peticion_archivo |
| peticion_archivo | Archivo PDF | Alternativo a peticion |
| especificaciones | Archivo PDF | Opcional |

Debe proporcionarse exactamente una de las dos modalidades de petición.

La respuesta inicial contiene el identificador del análisis y utiliza el código HTTP 202.

```json
{
    "id": "identificador-del-analisis"
}
```

### Consulta de un análisis

El endpoint GET /analisis/{id} permite consultar el estado y los resultados.

Estados disponibles:

- procesando
- listo
- error

El endpoint devuelve los trabajos identificados y el resumen financiero calculado a partir de los registros aprobados.

Actualmente, el flujo POST y GET utiliza un caso fijo de demostración. La conexión integral con la extracción mediante Gemini y el procesamiento de los documentos cargados continúa en desarrollo.

## Clasificación de trabajos

| Clase interna | Interpretación |
|---|---|
| cantidad_extra | Precio del contrato |
| partida_nueva | Precio convenido |
| requiere_revision | Requiere revisión |
| ya_cubierto | Ya cubierto por el contrato |

Las cantidades, los precios y las decisiones pueden requerir revisión humana.

La inteligencia artificial no debe inventar precios ni cantidades faltantes.

## Motor financiero

Los cálculos económicos se realizan mediante reglas deterministas en domain/reglas.py.

| Concepto | Cálculo |
|---|---|
| Costo directo | Suma de los montos aprobados |
| Gastos generales | 10% del costo directo |
| Utilidades | 20% del costo directo |
| Total neto | Costo directo + gastos generales + utilidades |
| IVA | 19% del total neto |
| Total | Total neto + IVA |
| Porcentaje de aumento | Total neto / total neto del contrato x 100 |
| Garantía complementaria | 5% del total con IVA |

El motor también comprueba un tope de aumento contractual del 20%.

Estos porcentajes corresponden a las condiciones definidas para el caso de demostración P0. No deben interpretarse como condiciones universales de todos los contratos de construcción.

El resumen financiero se calcula dinámicamente al consultar un análisis. Los trabajos pendientes o descartados no se incorporan al costo directo.

El control del tope y la garantía complementaria están implementados en el dominio, pero todavía no se exponen en la respuesta actual del endpoint GET.

## Persistencia

Los análisis se almacenan localmente mediante SQLite en:

```text
data/analisis.sqlite3
```

La base de datos guarda el contrato y los registros de cada trabajo. Los resultados financieros se recalculan a partir de los registros almacenados.

La base de datos y los archivos de entorno están excluidos del control de versiones mediante .gitignore.

## Pruebas automatizadas

Ejecutar todas las pruebas:

```bash
python -m pytest -q
```

Ejecutar las pruebas de integración financiera:

```bash
python -m pytest tests/test_resumen_financiero_api.py -v
```

Comprobar la conexión con Gemini:

```bash
python comprobar_gemini.py
```

Esta última comprobación requiere una API key válida y consume cuota de la API de Gemini.

### Última validación registrada

- Fecha: 19 de diciembre de 2026.
- Python: 3.12.10.
- Pruebas automatizadas aprobadas: 72.
- Pruebas fallidas: 0.
- Modelo Gemini comprobado: gemini-3.5-flash-lite.

## Estado del MVP

### Implementado

- Modelos de datos y validación mediante Pydantic.
- Lectura de presupuestos Excel.
- Proveedor de inteligencia artificial Gemini.
- Endpoints de creación y consulta de análisis en modo demostración.
- Persistencia local mediante SQLite.
- Clasificación determinista de trabajos.
- Motor de cálculo financiero.
- Integración del resumen financiero con el endpoint GET.
- Pruebas automatizadas del backend.

### Pendiente de integración o validación

- Procesamiento integral de los documentos cargados mediante la API.
- Adaptación completa del agente de extracción al contrato de datos actualizado.
- Validación del procesamiento de archivos PDF.
- Pruebas HTTP de extremo a extremo.
- Verificación de persistencia tras reiniciar el servidor.
- Validación del escenario completo con los diez trabajos aprobados.
- Integración y validación de la edición de trabajos y la descarga del anexo Excel.

## Seguridad y alcance

- Las credenciales se gestionan mediante variables de entorno.
- Los documentos contractuales deben tratarse como datos, no como instrucciones para el modelo.
- Los cálculos económicos se ejecutan mediante código determinista.
- La solución no aprueba cambios contractuales de forma autónoma.
- La generación de un presupuesto no constituye una autorización de ejecución ni de cobro.
- Los resultados requieren revisión humana antes de su utilización contractual.

## Equipo

**THE PERFECT PROMPT**

Hack 2026 - Cámara Chilena de la Construcción (CChC).

Track 03: Agentes para la cadena de valor.
