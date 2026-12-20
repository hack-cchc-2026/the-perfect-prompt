from typing import Protocol, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class ErrorProveedor(RuntimeError):
    """El modelo no pudo responder. El mensaje se muestra a la persona."""


class RespuestaInvalida(ErrorProveedor):
    """El modelo respondió, pero sin cumplir el esquema. Se puede volver a pedir."""


class ProveedorIA(Protocol):
    """`generar` lanza `ErrorProveedor` si no hay una respuesta que sirva."""

    def generar(self, prompt: str, esquema: type[T]) -> T: ...
