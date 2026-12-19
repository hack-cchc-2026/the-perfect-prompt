# The Perfect Prompt

Agente de IA para la cadena de valor de la construcción, Hack CChC 2026. La demo se presenta el domingo 20 dic 2026 a las 10:00. El jurado evalúa impacto, profundidad técnica y viabilidad de implementación.

## Definiciones del equipo

Si un `TODO` afecta la tarea, pregunta antes de asumir. Cuando el equipo lo defina, reemplázalo aquí.

- Usuario concreto: `TODO`
- Problema: `TODO`
- Flujo de la demo (entrada → agente → salida accionable): `TODO`
- Métrica de impacto (de X a Y): `TODO`
- Stack: Python 3.12, FastAPI, Pydantic y pytest. Frontend en `frontend/` (React + Vite + TypeScript), separado del backend. Proveedor de modelo por definir, aislado tras una interfaz en `agent/`.

## Prioridades

- **Tracer bullet:** primero el flujo completo de punta a punta con datos realistas; las funciones nuevas vienen cuando la demo ya corre. Si una tarea no acerca la demo, dilo.
- **Agente, no chatbot:** lee documentos del rubro, decide, usa herramientas y deja un documento, alerta o registro accionable.
- **Cálculos y reglas de negocio en código:** el modelo interpreta y decide; el código calcula y valida la salida del modelo.
- Prefiere herramientas abiertas con licencia clara: cuentan para la viabilidad.

## Forma de trabajo

- Responde y documenta en español, conciso.
- Antes de programar algo no trivial, propón un plan corto y espera confirmación.
- Varios integrantes trabajan en paralelo, cada uno con su agente. Edita solo el módulo de tu sesión; si no está claro cuál es, pregunta. Si necesitas cambiar una interfaz que usa otro módulo, avisa primero para que el equipo coordine.

## Código

- TDD para extracción de documentos, cálculos, reglas de negocio, validación de la salida del modelo y todo bug que haya roto la demo. UI y prototipos descartables van sin tests.
- Datos de ejemplo realistas del rubro, con personas y empresas ficticias.

## Git

- Repo oficial de la competencia y **público**: todo lo que subas, en cualquier rama, queda a la vista.
- Trabaja en una rama nueva y corta, con commits pequeños, y súbelos con push.
- Antes de cada push, trae lo último de `main` con merge y revisa la lista de archivos y el diff. Nunca uses `push --force`.
- Nunca subas claves ni archivos `.env`. Las claves viven solo en `.env`: confirma que `.gitignore` lo cubre antes de crearlo, y registra cada variable, sin su valor, en `.env.example`.
- `main` siempre desplegable: se integra por PR, con los tests y la demo completa corridos y la confirmación del usuario.
