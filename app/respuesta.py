"""Armado de la respuesta de un análisis desde lo guardado. Lo comparten el GET y el PATCH."""

from decimal import Decimal

from app.esquemas import AnalisisRespuesta
from domain.bases import Bases
from domain.ejecucion import repartir_ejecucion
from domain.modelos import ContratoLeido
from domain.reglas import GARANTIA, TOPE_AUMENTO, Registro, calcular, resumir
from domain.recomendacion import DatosPlazo, Recomendacion, ReglasMulta, recomendar
from domain.seguimiento import Seguimiento
from domain.sugerencia import sugerir_plazo


def leer_registros(datos: dict) -> tuple[ContratoLeido, list[Registro]]:
    contrato = ContratoLeido.model_validate(datos["contrato"])
    return contrato, [Registro.model_validate(r) for r in datos["registros"]]


def leer_seguimiento(datos: dict) -> Seguimiento:
    """Los análisis guardados antes del seguimiento no traen estas claves."""
    return Seguimiento.model_validate({c: datos[c] for c in ("anexo", "historial") if c in datos})


def leer_bases(datos: dict) -> Bases | None:
    return Bases.model_validate(datos["bases"]) if datos.get("bases") else None


def leer_topes(datos: dict) -> tuple[Decimal | int | None, Decimal | int | None]:
    """Tope de aumento y garantía. Con bases, solo valen los que se encontraron en ellas."""
    bases = leer_bases(datos)
    if bases is None:
        return TOPE_AUMENTO, GARANTIA
    return bases.porcentaje("tope_aumento_porcentaje"), bases.porcentaje("garantia_porcentaje")


def _recomendar(datos: dict, plazo: DatosPlazo, registros, partidas, resumen) -> Recomendacion:
    bases = leer_bases(datos)
    if bases is None:
        # Los análisis anteriores a la lectura de las bases guardaron los parámetros del caso.
        reglas = ReglasMulta.model_validate(datos["reglas_multa"]) if datos.get("reglas_multa") else None
        return recomendar(
            plazo, reglas, registros, partidas, resumen,
            sin_reglas="reglas de multa (no se cargaron las bases; para tener una recomendación, analiza de nuevo con ellas)",
        )  # fmt: skip
    return recomendar(
        plazo,
        None if bases.error else bases.reglas_multa(),
        registros,
        partidas,
        resumen,
        tope=leer_topes(datos)[0],
        fuente="las bases",
        sin_reglas="reglas de multa y tope de aumento (no se pudieron leer las bases)",
    )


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
        *leer_topes(datos),
    )
    resumen = resumen_completo.model_dump(
        exclude={"supera_tope", "garantia_complementaria"}
    )
    preliminares = [
        r.model_copy(update={"decision": "aprobada"})
        for r in registros
        if r.decision != "descartada"
        and calcular(r, contrato.partidas).clase != "requiere_revision"
        and (calcular(r, contrato.partidas).monto or 0) > 0
    ]
    preliminar = resumir(
        preliminares,
        contrato.partidas,
        contrato.total_neto,
        contrato.gastos_generales_porcentaje,
        contrato.utilidades_porcentaje,
        *leer_topes(datos),
    ).model_dump(
        mode="json",
        exclude={"supera_tope", "garantia_complementaria"},
    )
    plazo = DatosPlazo.model_validate(datos.get("plazo") or {})
    return AnalisisRespuesta(
        id=datos["id"],
        estado="listo",
        cotizaciones=datos.get("cotizaciones", {}),
        presupuesto_preliminar=preliminar,
        anexo=leer_seguimiento(datos).anexo,
        plazo=plazo,
        bases=leer_bases(datos),
        recomendacion=_recomendar(datos, plazo, registros, contrato.partidas, resumen_completo),
        sugerencia=sugerir_plazo(registros, contrato.partidas, holgura=plazo.holgura or 0),
        ejecucion=repartir_ejecucion(registros, contrato.partidas),
        grabada=grabada,
        trabajos=[calcular(r, contrato.partidas) for r in registros],
        **resumen,
    )
