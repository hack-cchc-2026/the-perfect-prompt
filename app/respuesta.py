"""Armado de la respuesta de un análisis desde lo guardado. Lo comparten el GET y el PATCH."""

from app.esquemas import AnalisisRespuesta
from domain.modelos import ContratoLeido
from domain.reglas import Registro, calcular, resumir
from domain.recomendacion import DatosPlazo, ReglasMulta, recomendar
from domain.seguimiento import Seguimiento


def leer_registros(datos: dict) -> tuple[ContratoLeido, list[Registro]]:
    contrato = ContratoLeido.model_validate(datos["contrato"])
    return contrato, [Registro.model_validate(r) for r in datos["registros"]]


def leer_seguimiento(datos: dict) -> Seguimiento:
    """Los análisis guardados antes del seguimiento no traen estas claves."""
    return Seguimiento.model_validate({c: datos[c] for c in ("anexo", "historial") if c in datos})


def armar_respuesta(datos: dict) -> AnalisisRespuesta:
    grabada = datos.get("grabada", False)  # Los análisis anteriores no traen la clave.
    if datos["estado"] != "listo":
        return AnalisisRespuesta(id=datos["id"], estado=datos["estado"], error=datos["error"], grabada=grabada)

    contrato, registros = leer_registros(datos)
    # El tope y la garantía aún no están acordados para la API.
    resumen_completo = resumir(
        registros,
        contrato.partidas,
        contrato.total_neto,
        contrato.gastos_generales_porcentaje,
        contrato.utilidades_porcentaje,
    )
    resumen = resumen_completo.model_dump(
        exclude={"supera_tope", "garantia_complementaria"}
    )
    plazo = DatosPlazo.model_validate(datos.get("plazo") or {})
    reglas_multa = (
        ReglasMulta.model_validate(datos["reglas_multa"])
        if datos.get("reglas_multa") is not None
        else None
    )
    return AnalisisRespuesta(
        id=datos["id"],
        estado="listo",
        anexo=leer_seguimiento(datos).anexo,
        plazo=plazo,
        recomendacion=recomendar(plazo, reglas_multa, registros, contrato.partidas, resumen_completo),
        grabada=grabada,
        trabajos=[calcular(r, contrato.partidas) for r in registros],
        **resumen,
    )
