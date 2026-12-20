"""Propuesta de datos de plazo. Cálculo determinista: el modelo no participa.

Estima los días que agregan los trabajos aprobados con rendimientos referenciales, y sugiere
holgura y ampliación. Todo es una propuesta que la persona acepta o ajusta: la ampliación solo
cuenta si el mandante la concede por escrito.
"""

import math
import unicodedata
from collections.abc import Iterable
from decimal import Decimal

from domain.modelos import Modelo, Partida
from domain.recomendacion import Metrica
from domain.reglas import Registro, calcular

# Rendimiento referencial de una cuadrilla tipo, en unidades por día. Son supuestos de la demo,
# no medidas de una obra: la empresa debe reemplazarlos por sus propios rendimientos.
# Gana la primera fila cuya palabra aparece en la descripción y cuya unidad coincide.
RENDIMIENTOS: tuple[tuple[str, str, float], ...] = (
    ("trazado", "m2", 400),
    ("demolicion", "m2", 15),
    ("hormigon", "m3", 5),
    ("enfierradura", "kg", 250),
    ("policarbonato", "m2", 20),
    ("deck", "m2", 12),
    ("pintura", "m2", 40),
    ("baranda", "ml", 6),
    ("pavimento", "m2", 15),
)
# Si ninguna palabra calza, se usa un rendimiento genérico por unidad.
RENDIMIENTO_POR_UNIDAD: dict[str, float] = {"m2": 20, "m3": 5, "ml": 8, "kg": 250}

ORIGEN_HOLGURA = "Sin programa de obra cargado: se asume 0 días, que es lo más conservador."


class DiasTrabajo(Modelo):
    id: str
    descripcion: str
    dias: float
    # Cómo se calculó, por ejemplo "28 m2 ÷ 15 m2/día".
    calculo: str


class SugerenciaPlazo(Modelo):
    dias_agregados: Metrica
    holgura: Metrica
    ampliacion: Metrica
    detalle: list[DiasTrabajo]
    # Trabajos aprobados que no se pudieron estimar, con el motivo.
    no_estimados: list[str]


def sugerir_plazo(registros: Iterable[Registro], partidas: Iterable[Partida], holgura: int = 0) -> SugerenciaPlazo:
    if holgura < 0:
        raise ValueError("La holgura no puede ser negativa.")
    partidas = list(partidas)
    detalle: list[DiasTrabajo] = []
    no_estimados: list[str] = []
    aprobados = 0
    for registro in registros:
        if registro.decision != "aprobada":
            continue
        trabajo = calcular(registro, partidas)
        if trabajo.clase == "ya_cubierto":
            continue
        aprobados += 1
        if not trabajo.cantidad_extra or not trabajo.unidad:
            no_estimados.append(f"{trabajo.descripcion}: sin cantidad para estimar.")
            continue
        rendimiento = _rendimiento(trabajo.descripcion, trabajo.unidad)
        if rendimiento is None:
            no_estimados.append(f"{trabajo.descripcion}: sin rendimiento conocido para {trabajo.unidad}.")
            continue
        detalle.append(
            DiasTrabajo(
                id=trabajo.id,
                descripcion=trabajo.descripcion,
                dias=trabajo.cantidad_extra / rendimiento,
                calculo=f"{_numero(trabajo.cantidad_extra)} {trabajo.unidad} ÷ {_numero(rendimiento)} {trabajo.unidad}/día",
            )
        )

    if not detalle:
        motivo = "Falta al menos un trabajo aprobado con cantidad para estimar los días."
        if aprobados:
            motivo = "Ningún trabajo aprobado se pudo estimar; ingresa los días a mano."
        return SugerenciaPlazo(
            dias_agregados=Metrica(valor=None, origen=motivo),
            holgura=Metrica(valor=holgura, origen=ORIGEN_HOLGURA),
            ampliacion=Metrica(valor=None, origen="Se calcula cuando hay días agregados."),
            detalle=[],
            no_estimados=no_estimados,
        )

    # Una sola cuadrilla, un trabajo tras otro: es el supuesto más conservador y fácil de explicar.
    dias = math.ceil(round(sum(d.dias for d in detalle), 6))
    ampliacion = max(0, dias - holgura)
    return SugerenciaPlazo(
        dias_agregados=Metrica(
            valor=dias,
            origen=(
                f"Suma de {len(detalle)} trabajos aprobados con rendimientos referenciales de una cuadrilla, "
                "uno tras otro, redondeada hacia arriba. Reemplaza los rendimientos por los de tu empresa."
            ),
        ),
        holgura=Metrica(valor=holgura, origen=ORIGEN_HOLGURA),
        ampliacion=Metrica(
            valor=ampliacion,
            origen="Días agregados menos holgura. Es lo que hay que pedir para no tener atraso; solo vale si el mandante la concede por escrito.",
        ),
        detalle=detalle,
        no_estimados=no_estimados,
    )


def _rendimiento(descripcion: str, unidad: str) -> float | None:
    texto = _sin_tildes(descripcion)
    unidad = _unidad(unidad)
    for palabra, unidad_fila, rendimiento in RENDIMIENTOS:
        if palabra in texto and unidad_fila == unidad:
            return rendimiento
    return RENDIMIENTO_POR_UNIDAD.get(unidad)


def _unidad(unidad: str) -> str:
    u = unidad.strip().lower().rstrip(".").replace("²", "2").replace("³", "3")
    return {"mt2": "m2", "mts2": "m2", "mt3": "m3", "mts3": "m3", "m": "ml", "mt": "ml"}.get(u, u)


def _sin_tildes(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")


def _numero(valor: float) -> str:
    return format(Decimal(str(round(valor, 2))).normalize(), "f").replace(".", ",")
