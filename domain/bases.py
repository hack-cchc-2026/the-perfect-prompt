"""Reglas del contrato leídas de las bases y ya comprobadas contra su texto."""

from decimal import Decimal
from typing import Literal, get_args

from domain.modelos import Cita, Modelo
from domain.recomendacion import ReglasMulta

NombreRegla = Literal[
    "dias_tramo_inicial",
    "tasa_tramo_inicial_por_mil",
    "tasa_desde_sexto_porcentaje",
    "tope_porcentaje",
    "tope_aumento_porcentaje",
    "garantia_porcentaje",
]
Unidad = Literal["días", "‰", "%"]

NOMBRES_REGLAS: tuple[NombreRegla, ...] = get_args(NombreRegla)
UNIDADES: dict[NombreRegla, Unidad] = {
    "dias_tramo_inicial": "días",
    "tasa_tramo_inicial_por_mil": "‰",
    "tasa_desde_sexto_porcentaje": "%",
    "tope_porcentaje": "%",
    "tope_aumento_porcentaje": "%",
    "garantia_porcentaje": "%",
}


class ReglaBases(Modelo):
    """Sin `valor` es una regla no encontrada, y `detalle` dice por qué."""

    nombre: NombreRegla
    unidad: Unidad
    valor: float | None = None
    cita: Cita | None = None
    detalle: str | None = None


class Bases(Modelo):
    """Trae siempre todas las reglas. `error` es la falla del modelo, si no pudo leerlas."""

    error: str | None = None
    reglas: list[ReglaBases]

    def regla(self, nombre: NombreRegla) -> ReglaBases:
        return next(r for r in self.reglas if r.nombre == nombre)

    def valor(self, nombre: NombreRegla) -> float | None:
        return self.regla(nombre).valor

    def porcentaje(self, nombre: NombreRegla) -> Decimal | None:
        valor = self.valor(nombre)
        return None if valor is None else Decimal(str(valor))

    def reglas_multa(self) -> ReglasMulta:
        dias = self.valor("dias_tramo_inicial")
        return ReglasMulta(
            dias_tramo_inicial=None if dias is None else int(dias),
            tasa_tramo_inicial_por_mil=self.porcentaje("tasa_tramo_inicial_por_mil"),
            tasa_desde_sexto_porcentaje=self.porcentaje("tasa_desde_sexto_porcentaje"),
            tope_porcentaje=self.porcentaje("tope_porcentaje"),
        )
