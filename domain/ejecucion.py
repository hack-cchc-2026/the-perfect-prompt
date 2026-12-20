"""Qué parte del presupuesto ejecuta el contratista y qué parte, un tercero.

Es una exposición, no una probabilidad de falla: no interviene en la recomendación.
"""

from collections.abc import Iterable

from domain.modelos import Modelo, Partida
from domain.reglas import Registro, calcular

AVISO_SUBCONTRATADO = (
    "Hay trabajos subcontratados aprobados: confirma su precio y plazo con quien los ejecutará antes de comprometerte."
)


class Ejecucion(Modelo):
    """Porcentajes del costo directo de los trabajos aprobados. Siempre suman 100."""

    propio_porcentaje: float
    subcontratado_porcentaje: float
    # Nulo si no hay trabajos subcontratados aprobados.
    aviso: str | None


def repartir_ejecucion(registros: Iterable[Registro], partidas: Iterable[Partida]) -> Ejecucion | None:
    """Nulo si no hay trabajos aprobados con monto."""
    partidas = list(partidas)
    montos = [(r.subcontratado, calcular(r, partidas).monto or 0) for r in registros if r.decision == "aprobada"]
    total = sum(monto for _, monto in montos)
    subcontratado = sum(monto for es_subcontratado, monto in montos if es_subcontratado)
    if total == 0:
        return None
    centesimas = round(subcontratado * 10_000 / total)
    if 0 < subcontratado < total:
        # Una parte mínima no se muestra como 0 % ni la otra como 100 %.
        centesimas = min(max(centesimas, 1), 9_999)
    return Ejecucion(
        propio_porcentaje=(10_000 - centesimas) / 100,
        subcontratado_porcentaje=centesimas / 100,
        aviso=AVISO_SUBCONTRATADO if subcontratado else None,
    )
