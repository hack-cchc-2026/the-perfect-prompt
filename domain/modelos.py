from decimal import Decimal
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
    pagina: int | None = Field(default=None, ge=1)


class Partida(Modelo):
    codigo: str
    descripcion: str
    unidad: str
    cantidad: float = Field(ge=0)
    precio_unitario: int = Field(ge=0)
    celda_origen: str | None = None


class Duda(Modelo):
    tipo: Literal["calce", "cantidad", "cita"]
    texto: str


class TrabajoExtraido(Modelo):
    id: str
    descripcion: str
    capitulo: str | None = None

    partida: str | None = None
    cantidad: float | None = Field(default=None, ge=0)
    unidad: str | None = None

    tipo_cantidad: Literal[
        "total",
        "adicional",
        "ambigua"
    ] = "ambigua"

    motivo: str

    citas: list[Cita] = Field(default_factory=list)
    dudas: list[Duda] = Field(default_factory=list)


class ContratoLeido(Modelo):
    partidas: list[Partida]
    total_neto: int = Field(ge=0)
    # Valores por defecto para análisis guardados antes de persistir las tasas del contrato.
    gastos_generales_porcentaje: Decimal = Field(default=Decimal("10"), ge=0)
    utilidades_porcentaje: Decimal = Field(default=Decimal("20"), ge=0)
    mandante: str | None = None
    proyecto: str | None = None
    direccion: str | None = None
