from typing import Literal
from pydantic import BaseModel, Field, ConfigDict


class Modelo(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        allow_inf_nan=False
    )


class Cita(Modelo):
    documento: str
    fragmento: str


class Partida(Modelo):
    codigo: str
    descripcion: str
    unidad: str
    cantidad: float = Field(ge=0)
    precio_unitario: int = Field(ge=0)
    celda_origen: str


class TrabajoExtraido(Modelo):
    id: str
    descripcion: str
    partida: str | None = None
    cantidad_pedida: float | None = Field(
        default=None, ge=0
    )
    tipo_cantidad: Literal[
        "total",
        "adicional",
        "ambigua"
    ] = "ambigua"

    unidad: str | None = None
    motivo: str
    citas: list[Cita] = Field(default_factory=list)
    faltantes: list[str] = Field(default_factory=list)
    dudas: list[str] = Field(default_factory=list)
