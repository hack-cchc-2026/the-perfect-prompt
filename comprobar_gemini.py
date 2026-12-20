import os
import time
from typing import Literal

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel

load_dotenv()

MODEL = os.getenv(
    "GEMINI_MODEL", "gemini-2.5-flash"
)

API_KEY = os.environ["GEMINI_API_KEY"]

client = genai.Client(api_key=API_KEY)


class Trabajo(BaseModel):
    id: str
    descripcion: str
    partida: str | None
    cantidad: float | None
    unidad: str | None
    clasificacion: Literal[
        "Ya cubierto",
        "Cantidad extra",
        "Partida nueva",
        "Requiere revisión"
    ]
    justificacion: str
    evidencia: str


class ResultadoAnalisis(BaseModel):
    trabajos: list[Trabajo]


prompt = """
Eres un analista documental de construcción.

PRESUPUESTO CONTRACTUAL:
P-001 | Hormigón | 100 m3
P-002 | Pintura interior | 200 m2
P-003 | Instalación eléctrica | 50 unidades

SOLICITUD DE TRABAJOS:
T1: Ejecutar 80 m3 de hormigón.
T2: Ejecutar un total de 250 m2 de pintura interior.
T3: Instalar una cubierta metálica de 30 m2.
T4: Modificar las instalaciones eléctricas,
    sin especificar cantidades.

Clasifica cada trabajo:

- Ya cubierto: existe y no supera la cantidad contratada.
- Cantidad extra: existe, pero supera la cantidad contratada.
- Partida nueva: no existe en el presupuesto.
- Requiere revisión: información insuficiente o ambigua.

Extrae los cuatro trabajos.
Justifica cada clasificación con evidencia documental.
No inventes cantidades ni códigos.
"""

inicio = time.perf_counter()

response = client.models.generate_content(
    model=MODEL,
    contents=prompt,
    config=types.GenerateContentConfig(
        response_mime_type="application/json",
        response_schema=ResultadoAnalisis,
        temperature=0.1
    )
)

tiempo = time.perf_counter() - inicio

resultado = ResultadoAnalisis.model_validate_json(
    response.text
)

esperados = {
    "T1": "Ya cubierto",
    "T2": "Cantidad extra",
    "T3": "Partida nueva",
    "T4": "Requiere revisión"
}

obtenidos = {
    t.id: t.clasificacion
    for t in resultado.trabajos
}

correcto = (
    len(resultado.trabajos) == 4
    and obtenidos == esperados
)

print("\n--- RESULTADOS ---")
print(resultado.model_dump_json(indent=2))

print("\n--- METRICAS ---")
print("Modelo solicitado:", MODEL)
print("Modelo utilizado:", response.model_version)
print("Tiempo:", round(tiempo, 2), "segundos")

uso = response.usage_metadata

if uso:
    print("Tokens entrada:", uso.prompt_token_count)
    print("Tokens salida:", uso.candidates_token_count)
    print("Tokens razonamiento:", uso.thoughts_token_count or 0)
    print("Tokens totales:", uso.total_token_count)

print("Esquema Pydantic: VALIDO")
print("Clasificacion:", "CORRECTA" if correcto else "INCORRECTA")

if not correcto:
    raise SystemExit(1)