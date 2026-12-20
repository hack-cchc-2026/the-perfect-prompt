"""Estado del anexo ante el mandante e historial de cambios. Código puro: la fecha la da quien llama."""

from collections.abc import Iterable
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel

from domain.modelos import Modelo, Partida
from domain.recomendacion import CambioPlazo, DatosPlazo, actualizar_plazo
from domain.reglas import Cambio, CambioInvalido, Registro, aplicar_cambio, calcular

EstadoAnexo = Literal["pendiente", "aprobado", "rechazado"]
Valor = str | bool | int | float | None


class AnexoAprobado(Exception):
    """El mensaje se muestra a la persona."""


class Anexo(Modelo):
    """Estado que marca la persona. El documento es la aprobación escrita del mandante."""

    estado: EstadoAnexo = "pendiente"
    documento_numero: str | None = None
    documento_fecha: date | None = None


class CambioAnexo(BaseModel):
    """Cuerpo del PATCH. El documento solo se usa al aprobar."""

    estado: EstadoAnexo
    documento_numero: str | None = None
    documento_fecha: date | None = None


class Entrada(BaseModel):
    """Un campo que cambió. Sin `trabajo_id`, el cambio es del anexo completo."""

    trabajo_id: str | None
    campo: str
    valor_anterior: Valor
    valor_nuevo: Valor
    fecha: datetime


class Seguimiento(BaseModel):
    """Lo que se guarda junto a los trabajos. Los análisis antiguos no lo traen y parten de aquí."""

    anexo: Anexo = Anexo()
    historial: list[Entrada] = []


def corregir_trabajo(
    seguimiento: Seguimiento, registro: Registro, cambio: Cambio, partidas: Iterable[Partida], ahora: datetime
) -> tuple[Registro, Seguimiento]:
    """Aplica el cambio y lo registra. Cambiar un presupuesto rechazado lo deja pendiente otra vez.

    Marcar quién ejecuta no cuenta: es un dato interno que no cambia lo que vio el mandante.
    """
    if seguimiento.anexo.estado == "aprobado":
        raise AnexoAprobado("El presupuesto está aprobado. Para cambiar un trabajo, primero vuelve el presupuesto a pendiente.")
    partidas = list(partidas)
    nuevo = aplicar_cambio(registro, cambio, partidas)
    anexo = seguimiento.anexo
    cambia_presupuesto = nuevo.model_copy(update={"subcontratado": registro.subcontratado}) != registro
    if anexo.estado == "rechazado" and cambia_presupuesto:
        anexo = Anexo()
    entradas = _comparar(
        registro.extraido.id,
        _vigente(registro, partidas),
        _vigente(nuevo, partidas),
        ahora,
        confirmados=_confirmados(registro, nuevo, cambio, partidas),
    )
    return nuevo, _registrar(seguimiento, anexo, entradas, ahora)


def cambiar_anexo(
    seguimiento: Seguimiento,
    cambio: CambioAnexo,
    registros: Iterable[Registro],
    partidas: Iterable[Partida],
    ahora: datetime,
) -> Seguimiento:
    anexo = Anexo(estado=cambio.estado)
    if cambio.estado == "aprobado":
        anexo.documento_numero = (cambio.documento_numero or "").strip() or None
        anexo.documento_fecha = cambio.documento_fecha
        faltan = [
            nombre
            for nombre, valor in (("el número", anexo.documento_numero), ("la fecha", anexo.documento_fecha))
            if valor is None
        ]
        if faltan:
            raise CambioInvalido(f"Para aprobar el presupuesto falta {' y '.join(faltan)} del documento del mandante.")
        partidas = list(partidas)
        if not any(r.decision == "aprobada" and calcular(r, partidas).monto for r in registros):
            raise CambioInvalido("Para aprobar el presupuesto debe haber al menos un trabajo aprobado con monto.")
    return _registrar(seguimiento, anexo, [], ahora)


def cambiar_plazo(seguimiento: Seguimiento, plazo: DatosPlazo, cambio: CambioPlazo) -> DatosPlazo:
    if seguimiento.anexo.estado == "aprobado":
        raise AnexoAprobado("El presupuesto está aprobado. Para cambiar el plazo, primero vuelve a pendiente.")
    return actualizar_plazo(plazo, cambio)


def _registrar(seguimiento: Seguimiento, anexo: Anexo, entradas: list[Entrada], ahora: datetime) -> Seguimiento:
    del_anexo = _comparar(None, _datos_anexo(seguimiento.anexo), _datos_anexo(anexo), ahora)
    return Seguimiento(anexo=anexo, historial=[*seguimiento.historial, *entradas, *del_anexo])


def _comparar(
    trabajo_id: str | None,
    antes: dict[str, Valor],
    despues: dict[str, Valor],
    ahora: datetime,
    confirmados: Iterable[str] = (),
) -> list[Entrada]:
    return [
        Entrada(trabajo_id=trabajo_id, campo=c, valor_anterior=antes[c], valor_nuevo=despues[c], fecha=ahora)
        for c in antes
        if antes[c] != despues[c] or c in confirmados
    ]


def _confirmados(registro: Registro, nuevo: Registro, cambio: Cambio, partidas: list[Partida]) -> set[str]:
    """Enviar el mismo ítem o cantidad también es una corrección si cambia la clase o el monto."""
    antes, despues = calcular(registro, partidas), calcular(nuevo, partidas)
    if (antes.clase, antes.monto) == (despues.clase, despues.monto):
        return set()
    return cambio.model_fields_set & {"partida", "cantidad"}


def _vigente(registro: Registro, partidas: list[Partida]) -> dict[str, Valor]:
    """Lo corregido o, si no hay corrección, lo extraído. El precio es el del ítem o el convenido."""
    e, c = registro.extraido, registro.correccion
    return {
        "partida": c.partida if c.cambia_partida else e.partida,
        "cantidad": c.cantidad if c.cantidad is not None else e.cantidad,
        "precio_unitario": calcular(registro, partidas).precio_unitario,
        "decision": registro.decision,
        "subcontratado": registro.subcontratado,
    }


def _datos_anexo(anexo: Anexo) -> dict[str, Valor]:
    datos = anexo.model_dump(mode="json")
    return {"estado_anexo": datos.pop("estado"), **datos}
