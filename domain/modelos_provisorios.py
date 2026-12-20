"""Tipos provisorios: se reemplazan por `domain/modelos.py` cuando llegue el esqueleto."""

from typing import Literal

from pydantic import BaseModel


class Cita(BaseModel):
    documento: str
    fragmento: str


class Partida(BaseModel):
    codigo: str
    descripcion: str
    unidad: str
    cantidad: float
    precio_unitario: int


class Duda(BaseModel):
    """`tipo` indica qué dato de la persona la resuelve: ver `_sigue_abierta` en `reglas.py`."""

    tipo: Literal["calce", "cantidad", "cita"]
    texto: str


class TrabajoExtraido(BaseModel):
    """Lo que entrega `agent/`: sin clase ni montos."""

    id: str
    descripcion: str
    partida: str | None
    cantidad: float | None
    unidad: str | None
    tipo_cantidad: Literal["total", "adicional", "ambigua"]
    motivo: str
    citas: list[Cita]
    dudas: list[Duda] = []
