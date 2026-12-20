from agent.cotizador import deduplicar_cotizaciones
"""Cotizacion automatica de partidas nuevas sin precio."""

import logging

from agent.cotizador import (
    cotizar_trabajo,
    evidencia_autocompletable,
)
from domain.reglas import (
    Registro,
    Cambio,
    calcular,
    aplicar_cambio,
)

logger = logging.getLogger(__name__)


def cotizar_partidas_nuevas(
    registros,
    partidas,
    cotizador=None,
):
    if cotizador is None:
        cotizador = cotizar_trabajo

    partidas = list(partidas)
    actualizados = []
    referencias = {}

    for registro in registros:

        trabajo = calcular(registro, partidas)
        nuevo = registro

        elegible = (
            trabajo.clase == "partida_nueva"
            and trabajo.partida is None
            and trabajo.precio_unitario is None
            and trabajo.decision == "pendiente"
            and bool(trabajo.unidad)
        )

        if not elegible:
            actualizados.append(registro)
            continue

        try:
            resultados = cotizador(
                descripcion=" | ".join(
                    [trabajo.descripcion]
                    + [
                        cita.fragmento
                        for cita in trabajo.citas
                        if cita.documento == "peticion"
                    ]
                ),
                unidad=trabajo.unidad,
            )

            resultados = deduplicar_cotizaciones(resultados)
            referencias[trabajo.id] = {
                "estado": "sin_precio",
                "seleccionada": None,
                "alternativas": [
                    c.model_dump(mode="json")
                    for c in resultados
                ],
            }

            aptas = [
                c for c in resultados
                if c.apta
                and c.precio_neto is not None
                and c.precio_neto > 0
            ]

            if aptas:
                referencias[trabajo.id]["estado"] = (
                    "requiere_validacion"
                )

            acreditadas = [
                c for c in aptas
                if evidencia_autocompletable(c)
            ]

            if acreditadas:
                acreditadas.sort(
                    key=lambda c: c.precio_neto
                )

                seleccionada = acreditadas[
                    len(acreditadas) // 2
                ]

                nuevo = aplicar_cambio(
                    registro,
                    Cambio(
                        precio_unitario=seleccionada.precio_neto
                    ),
                    partidas,
                )

                referencias[trabajo.id]["estado"] = (
                    "precio_propuesto"
                )

                referencias[trabajo.id]["seleccionada"] = (
                    seleccionada.model_dump(mode="json")
                )

        except Exception:
            logger.warning(
                "Fallo la cotizacion del trabajo %s",
                trabajo.id,
            )

            referencias[trabajo.id] = {
                "estado": "error",
                "seleccionada": None,
                "alternativas": [],
            }

        actualizados.append(nuevo)

    return actualizados, referencias


def cotizar_trabajo_unico(registro, partidas, consulta=None, cotizador=None):
    """Cotiza un trabajo a pedido de la persona. Muestra referencias; no cambia el precio."""
    if cotizador is None:
        cotizador = cotizar_trabajo

    trabajo = calcular(registro, list(partidas))
    if not trabajo.unidad:
        raise ValueError("El trabajo no tiene unidad, así que no se puede comparar precios.")

    descripcion = (consulta or "").strip() or " | ".join(
        [trabajo.descripcion]
        + [cita.fragmento for cita in trabajo.citas if cita.documento == "peticion"]
    )
    resultados = deduplicar_cotizaciones(cotizador(descripcion=descripcion, unidad=trabajo.unidad))
    aptas = any(c.apta and c.precio_neto for c in resultados)
    return {
        "estado": "requiere_validacion" if aptas else "sin_precio",
        "seleccionada": None,
        "alternativas": [c.model_dump(mode="json") for c in resultados],
    }
