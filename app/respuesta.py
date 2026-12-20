"""Armado de la respuesta de un análisis desde lo guardado. Lo comparten el GET y el PATCH."""

from app.esquemas import AnalisisRespuesta
from domain.modelos import ContratoLeido
from domain.reglas import Registro, calcular, resumir


def leer_registros(datos: dict) -> tuple[ContratoLeido, list[Registro]]:
    contrato = ContratoLeido.model_validate(datos["contrato"])
    return contrato, [Registro.model_validate(r) for r in datos["registros"]]


def armar_respuesta(datos: dict) -> AnalisisRespuesta:
    grabada = datos.get("grabada", False)  # Los análisis anteriores no traen la clave.
    if datos["estado"] != "listo":
        return AnalisisRespuesta(id=datos["id"], estado=datos["estado"], error=datos["error"], grabada=grabada)

    contrato, registros = leer_registros(datos)
    # El tope y la garantía aún no están acordados para la API.
    resumen = resumir(registros, contrato.partidas, contrato.total_neto).model_dump(
        exclude={"supera_tope", "garantia_complementaria"}
    )
    return AnalisisRespuesta(
        id=datos["id"],
        estado="listo",
        grabada=grabada,
        trabajos=[calcular(r, contrato.partidas) for r in registros],
        **resumen,
    )
