"""Respaldo de la demo: responde con lo que Gemini contestó antes a los mismos documentos."""

import hashlib
import json
from pathlib import Path

from pydantic import ValidationError

from agent.provider import ErrorProveedor, ProveedorIA, T

RUTA = Path(__file__).resolve().parent.parent / "data" / "sample" / "respuesta-grabada.json"


def huella(prompt: str) -> str:
    return hashlib.sha256(prompt.encode("utf-8")).hexdigest()


class ProveedorGrabado:
    def __init__(self, ruta: Path = RUTA):
        try:
            self.respuestas = json.loads(Path(ruta).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.respuestas = None
        if not isinstance(self.respuestas, dict):
            raise ErrorProveedor("No se pudo leer la respuesta grabada. Vuelve a grabarla con grabar_respuesta.py.")

    def generar(self, prompt: str, esquema: type[T]) -> T:
        respuesta = self.respuestas.get(huella(prompt))
        if respuesta is None:
            raise ErrorProveedor(
                "La respuesta grabada solo sirve para los documentos de la demo. "
                "Carga esos documentos o desactiva RESPUESTA_GRABADA para consultar el modelo."
            )
        try:
            return esquema.model_validate(respuesta)
        except ValidationError:
            raise ErrorProveedor(
                "La respuesta grabada quedó desactualizada. Vuelve a grabarla con grabar_respuesta.py."
            ) from None


class Grabador:
    """Pasa los pedidos a otro proveedor y anota cada respuesta, sin el prompt."""

    def __init__(self, proveedor: ProveedorIA):
        self.proveedor = proveedor
        self.respuestas: dict[str, dict] = {}

    def generar(self, prompt: str, esquema: type[T]) -> T:
        resultado = self.proveedor.generar(prompt, esquema)
        self.respuestas[huella(prompt)] = resultado.model_dump(mode="json")
        return resultado

    def guardar(self, ruta: Path = RUTA) -> None:
        texto = json.dumps(self.respuestas, ensure_ascii=False, indent=2)
        Path(ruta).write_text(texto + "\n", encoding="utf-8")
