from typing import Protocol, TypeVar
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class ProveedorIA(Protocol):

    def generar(
        self,
        prompt: str,
        esquema: type[T]
    ) -> T:
        ...
