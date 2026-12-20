"""Recomendación de plazo y multa. Cálculo determinista, separado del agente."""

from decimal import Decimal, ROUND_HALF_UP
from typing import Literal

from pydantic import Field

from domain.modelos import Modelo, Partida
from domain.reglas import Registro, Resumen, TOPE_AUMENTO, calcular


class DatosPlazo(Modelo):
    dias_agregados: int | None = Field(default=None, ge=0, strict=True)
    holgura: int | None = Field(default=None, ge=0, strict=True)
    ampliacion: int | None = Field(default=None, ge=0, strict=True)


class CambioPlazo(Modelo):
    dias_agregados: int | None = Field(default=None, ge=0, strict=True)
    holgura: int | None = Field(default=None, ge=0, strict=True)
    ampliacion: int | None = Field(default=None, ge=0, strict=True)


class ReglasMulta(Modelo):
    dias_tramo_inicial: int | None = Field(default=None, ge=1, strict=True)
    tasa_tramo_inicial_por_mil: Decimal | None = Field(default=None, ge=0)
    tasa_desde_sexto_porcentaje: Decimal | None = Field(default=None, ge=0)
    tope_porcentaje: Decimal | None = Field(default=None, ge=0)


class Metrica(Modelo):
    valor: int | float | None
    origen: str


class Recomendacion(Modelo):
    estado: Literal["faltan_datos", "no_conviene", "conviene_condiciones", "conviene"]
    faltantes: list[str] = Field(default_factory=list)
    motivos: list[str] = Field(default_factory=list)
    dias_atraso: int | None
    dias_ampliacion_adicional: int | None
    utilidad: Metrica
    multa: Metrica
    resultado: Metrica
    porcentaje_contrato: Metrica
    tope_aumento: Metrica


def actualizar_plazo(actual: DatosPlazo, cambio: CambioPlazo) -> DatosPlazo:
    """Aplica solo campos enviados; `null` limpia un dato ingresado."""
    return actual.model_copy(update={campo: getattr(cambio, campo) for campo in cambio.model_fields_set})


def recomendar(
    plazo: DatosPlazo,
    reglas: ReglasMulta | None,
    registros: list[Registro],
    partidas: list[Partida],
    resumen: Resumen,
    tope: Decimal | int | None = TOPE_AUMENTO,
    fuente: str = "parámetros del caso",
    sin_reglas: str = "reglas de multa",
) -> Recomendacion:
    """`fuente` dice de dónde salen las reglas y `sin_reglas`, qué falta si `reglas` es nulo.

    `tope` debe ser el mismo con que se calculó `resumen`.
    """
    tope_texto = None if tope is None else _formatear_porcentaje(Decimal(tope))
    utilidad = Metrica(
        valor=resumen.utilidades,
        origen=f"Presupuesto: {_formatear_porcentaje(resumen.utilidades_porcentaje)} % del costo directo aprobado.",
    )
    porcentaje = Metrica(
        valor=resumen.porcentaje,
        origen="Total neto del presupuesto aprobado dividido por el total neto del contrato.",
    )
    tope_aumento = Metrica(
        valor=None if tope is None else float(tope),
        origen=(
            f"Según {fuente}: máximo {tope_texto} % del contrato neto."
            if tope is not None
            else "No se encontró en las bases."
        ),
    )
    faltantes = _faltantes(plazo, reglas, registros, partidas, resumen.total_contrato, sin_reglas)
    if reglas is not None and tope is None:
        faltantes.append("tope de aumento del contrato")
    dias_atraso = None
    dias_ampliacion_adicional = None
    if plazo.dias_agregados is not None and plazo.holgura is not None and plazo.ampliacion is not None:
        dias_atraso = max(0, plazo.dias_agregados - plazo.holgura - plazo.ampliacion)
        dias_ampliacion_adicional = dias_atraso or None

    multa = Metrica(valor=None, origen="No se puede calcular hasta completar los datos y las reglas de multa.")
    resultado = Metrica(valor=None, origen="Utilidad del presupuesto menos multa estimada.")
    if not faltantes and reglas is not None and dias_atraso is not None:
        multa_valor = _calcular_multa(resumen.total_contrato, dias_atraso, reglas)
        multa = Metrica(
            valor=multa_valor,
            origen=_origen_multa(reglas, fuente),
        )
        resultado_numero = resumen.utilidades - multa_valor
        resultado = Metrica(valor=resultado_numero, origen="Utilidad del presupuesto menos multa estimada.")
        motivos: list[str] = []
        if resultado_numero <= 0:
            motivos.append("El resultado estimado es cero o negativo.")
        if resumen.supera_tope:
            motivos.append(f"El presupuesto supera el tope de aumento de {tope_texto} % del contrato.")
        if resultado_numero <= 0 and dias_atraso > 0:
            motivos.append(
                f"El atraso estimado es de {dias_atraso} días; pide {dias_atraso} días adicionales de ampliación para eliminarlo."
            )
        if motivos:
            estado = "no_conviene"
        elif dias_atraso > 0 or (plazo.ampliacion or 0) > 0:
            estado = "conviene_condiciones"
            if dias_atraso > 0:
                motivos.append(
                    f"Hay {dias_atraso} días de atraso; pide {dias_atraso} días adicionales de ampliación para eliminarlo."
                )
            if (plazo.ampliacion or 0) > 0:
                motivos.append(
                    f"La ampliación solicitada de {plazo.ampliacion} días queda sujeta a aceptación del mandante."
                )
        else:
            estado = "conviene"
        return Recomendacion(
            estado=estado,
            faltantes=[],
            motivos=motivos,
            dias_atraso=dias_atraso,
            dias_ampliacion_adicional=dias_ampliacion_adicional,
            utilidad=utilidad,
            multa=multa,
            resultado=resultado,
            porcentaje_contrato=porcentaje,
            tope_aumento=tope_aumento,
        )

    return Recomendacion(
        estado="faltan_datos",
        faltantes=faltantes,
        dias_atraso=dias_atraso,
        dias_ampliacion_adicional=dias_ampliacion_adicional,
        utilidad=utilidad,
        multa=multa,
        resultado=resultado,
        porcentaje_contrato=porcentaje,
        tope_aumento=tope_aumento,
    )


def _faltantes(
    plazo: DatosPlazo,
    reglas: ReglasMulta | None,
    registros: list[Registro],
    partidas: list[Partida],
    total_contrato: int,
    sin_reglas: str,
) -> list[str]:
    faltantes = [
        etiqueta
        for campo, etiqueta in (
            ("dias_agregados", "días que agregan los trabajos"),
            ("holgura", "holgura"),
            ("ampliacion", "ampliación de plazo"),
        )
        if getattr(plazo, campo) is None
    ]
    campos_regla = (
        ("dias_tramo_inicial", "días del primer tramo"),
        ("tasa_tramo_inicial_por_mil", "tasa del primer tramo"),
        ("tasa_desde_sexto_porcentaje", "tasa desde el sexto día"),
        ("tope_porcentaje", "tope de multa"),
    )
    if reglas is None:
        faltantes.append(sin_reglas)
    else:
        faltantes.extend(
            f"reglas de multa: falta {etiqueta}"
            for campo, etiqueta in campos_regla
            if getattr(reglas, campo) is None
        )
    pendientes = [
        registro
        for registro in registros
        if registro.decision == "pendiente" and calcular(registro, partidas).clase != "ya_cubierto"
    ]
    if pendientes:
        cantidad_pendiente = len(pendientes)
        nombre = "trabajo" if cantidad_pendiente == 1 else "trabajos"
        faltantes.append(f"{cantidad_pendiente} {nombre} por decidir")
    if not any(registro.decision == "aprobada" for registro in registros):
        faltantes.append("ningún trabajo aprobado")
    if total_contrato <= 0:
        faltantes.append("total neto del contrato")
    return faltantes


def _calcular_multa(total_contrato: int, dias_atraso: int, reglas: ReglasMulta) -> int:
    dias_tramo, tasa_inicial, tasa_siguiente, tope_porcentaje = _reglas_completas(reglas)
    tramo_inicial = min(dias_atraso, dias_tramo)
    desde_el_siguiente = max(0, dias_atraso - dias_tramo)
    tasa = (
        Decimal(tramo_inicial) * Decimal(tasa_inicial) / Decimal(1000)
        + Decimal(desde_el_siguiente) * Decimal(tasa_siguiente) / Decimal(100)
    )
    multa_sin_tope = Decimal(total_contrato) * tasa
    tope = Decimal(total_contrato) * Decimal(tope_porcentaje) / Decimal(100)
    return int(min(multa_sin_tope, tope).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def _origen_multa(reglas: ReglasMulta, fuente: str) -> str:
    dias_tramo, *tasas = _reglas_completas(reglas)
    tasa_inicial, tasa_siguiente, tope_porcentaje = map(_formatear_porcentaje, tasas)
    return (
        f"Contrato neto × {fuente}: "
        f"{tasa_inicial} ‰ diario los primeros {dias_tramo} días, "
        f"{tasa_siguiente} % diario desde el día {dias_tramo + 1} y "
        f"tope de {tope_porcentaje} % del contrato neto."
    )


def _formatear_porcentaje(porcentaje: Decimal) -> str:
    return format(porcentaje.normalize(), "f").replace(".", ",")


def _reglas_completas(reglas: ReglasMulta) -> tuple[int, Decimal, Decimal, Decimal]:
    valores = (
        reglas.dias_tramo_inicial,
        reglas.tasa_tramo_inicial_por_mil,
        reglas.tasa_desde_sexto_porcentaje,
        reglas.tope_porcentaje,
    )
    dias_tramo, tasa_inicial, tasa_siguiente, tope_porcentaje = valores
    if dias_tramo is None or tasa_inicial is None or tasa_siguiente is None or tope_porcentaje is None:
        raise ValueError("Faltan parámetros de la regla de multa.")
    return dias_tramo, tasa_inicial, tasa_siguiente, tope_porcentaje
