import os
import time

import httpx
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types
from pydantic import ValidationError

from agent.provider import ErrorProveedor, RespuestaInvalida, T

MODELO = "gemini-3.5-flash-lite"
TIEMPO_LIMITE_MS = 60_000
# Segundos antes de cada reintento cuando el modelo está saturado.
ESPERAS = (1, 3)


def limpiar_esquema(objeto):
    """Gemini no acepta `additionalProperties`."""
    if isinstance(objeto, dict):
        return {k: limpiar_esquema(v) for k, v in objeto.items() if k != "additionalProperties"}
    if isinstance(objeto, list):
        return [limpiar_esquema(v) for v in objeto]
    return objeto


class GeminiProvider:
    def __init__(self, cliente=None):
        load_dotenv()
        self.modelo = os.getenv("GEMINI_MODEL") or MODELO
        if cliente is None:
            clave = os.getenv("GEMINI_API_KEY")
            if not clave:
                raise ErrorProveedor("Falta GEMINI_API_KEY en .env.")
            cliente = genai.Client(api_key=clave, http_options=types.HttpOptions(timeout=TIEMPO_LIMITE_MS))
        self.cliente = cliente

    def generar(self, prompt: str, esquema: type[T]) -> T:
        # `from None`: el error original puede traer la clave o los documentos.
        try:
            respuesta = self._pedir(prompt, esquema)
            texto = respuesta.text
        except errors.APIError as error:
            raise ErrorProveedor(_mensaje(error)) from None
        except httpx.TimeoutException:
            raise ErrorProveedor("El modelo tardó demasiado en responder. Intenta de nuevo.") from None
        except httpx.HTTPError:
            raise ErrorProveedor("No hay conexión con el modelo. Revisa la red e intenta de nuevo.") from None
        except ValueError:
            raise RespuestaInvalida("El modelo entregó una respuesta que no se puede leer.") from None

        if not texto:
            raise RespuestaInvalida("El modelo entregó una respuesta vacía. Intenta de nuevo.")
        try:
            return esquema.model_validate_json(texto)
        except ValidationError:
            raise RespuestaInvalida("El modelo entregó una respuesta con un formato inválido.") from None

    def _pedir(self, prompt: str, esquema: type[T]):
        for espera in (*ESPERAS, None):
            try:
                return self.cliente.models.generate_content(
                    model=self.modelo,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_json_schema=limpiar_esquema(esquema.model_json_schema()),
                        temperature=0.1,
                    ),
                )
            except errors.APIError as error:
                # 503: saturación pasajera. Los demás errores no mejoran al repetir.
                if error.code != 503 or espera is None:
                    raise
                time.sleep(espera)


def _mensaje(error: errors.APIError) -> str:
    if error.code == 429:
        return "Se agotó la cuota del modelo. Espera un momento e intenta de nuevo."
    if error.code in (401, 403) or "api key" in (error.message or "").lower():
        return "El modelo rechazó la clave. Revisa GEMINI_API_KEY."
    if error.code in (408, 504):
        return "El modelo tardó demasiado en responder. Intenta de nuevo."
    if error.code and error.code >= 500:
        return f"El modelo no está disponible en este momento (error {error.code}). Intenta de nuevo."
    return f"El modelo rechazó la solicitud (error {error.code})."
