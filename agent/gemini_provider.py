import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

from agent.provider import T

load_dotenv()


def limpiar_esquema(objeto):

    if isinstance(objeto, dict):
        return {
            clave: limpiar_esquema(valor)
            for clave, valor in objeto.items()
            if clave != "additionalProperties"
        }

    if isinstance(objeto, list):
        return [
            limpiar_esquema(elemento)
            for elemento in objeto
        ]

    return objeto


class GeminiProvider:

    def __init__(self):

        self.modelo = os.getenv(
            "GEMINI_MODEL",
            "gemini-3.5-flash-lite"
        )

        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise ValueError(
                "Falta GEMINI_API_KEY en .env"
            )

        self.cliente = genai.Client(
            api_key=api_key
        )

    def generar(
        self,
        prompt: str,
        esquema: type[T]
    ) -> T:

        esquema_json = limpiar_esquema(
            esquema.model_json_schema()
        )

        respuesta = self.cliente.models.generate_content(
            model=self.modelo,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_json_schema=esquema_json,
                temperature=0.1
            )
        )

        if not respuesta.text:
            raise ValueError(
                "Gemini devolvio una respuesta vacia"
            )

        return esquema.model_validate_json(
            respuesta.text
        )
