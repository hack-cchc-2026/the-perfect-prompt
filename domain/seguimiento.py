"""Estado del anexo ante el mandante e historial de cambios. Código puro: la fecha la da quien llama."""

from collections.abc import Iterable
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel

from domain.modelos import Modelo, Partida
from domain.reglas import Cambio, CambioInvalido, Registro, aplicar_cambio, calcular

EstadoAnexo = Literal["pendiente", "aprobado", "rechazado"]
Valor = str | int | float | None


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
    """Aplica el cambio y lo registra. Cambiar un anexo rechazado lo deja pendiente otra vez."""
    if seguimiento.anexo.estado == "aprobado":
        raise AnexoAprobado("El anexo está aprobado. Para cambiar un trabajo, primero vuelve el anexo a pendiente.")
    partidas = list(partidas)
    nuevo = aplicar_cambio(registro, cambio, partidas)
    anexo = seguimiento.anexo
    if anexo.estado == "rechazado" and nuevo != registro:
        anexo = Anexo()
    entradas = _comparar(registro.extraido.id, _vigente(registro, partidas), _vigente(nuevo, partidas), ahora)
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
            raise CambioInvalido(f"Para aprobar el anexo falta {' y '.join(faltan)} del documento del mandante.")
        partidas = list(partidas)
        if not any(r.decision == "aprobada" and calcular(r, partidas).monto for r in registros):
            raise CambioInvalido("Para aprobar el anexo debe haber al menos un trabajo aprobado con monto.")
    return _registrar(seguimiento, anexo, [], ahora)


def _registrar(seguimiento: Seguimiento, anexo: Anexo, entradas: list[Entrada], ahora: datetime) -> Seguimiento:
    del_anexo = _comparar(None, _datos_anexo(seguimiento.anexo), _datos_anexo(anexo), ahora)
    return Seguimiento(anexo=anexo, historial=[*seguimiento.historial, *entradas, *del_anexo])


def _comparar(
    trabajo_id: str | None, antes: dict[str, Valor], despues: dict[str, Valor], ahora: datetime
) -> list[Entrada]:
    return [
        Entrada(trabajo_id=trabajo_id, campo=c, valor_anterior=antes[c], valor_nuevo=despues[c], fecha=ahora)
        for c in antes
        if antes[c] != despues[c]
    ]


def _vigente(registro: Registro, partidas: list[Partida]) -> dict[str, Valor]:
    """Lo corregido o, si no hay corrección, lo extraído. El precio es el del ítem o el convenido."""
    e, c = registro.extraido, registro.correccion
    trabajo = calcular(registro, partidas)
    cantidad = c.cantidad if c.cantidad is not None else e.cantidad
    # Un total pedido incluye lo contratado: lo que se cobra es solo la diferencia.
    if c.cantidad is None and e.tipo_cantidad == "total" and trabajo.cantidad_extra is not None:
        cantidad = trabajo.cantidad_extra
    return {
        "partida": c.partida if c.cambia_partida else e.partida,
        "cantidad": cantidad,
        "precio_unitario": trabajo.precio_unitario,
        "decision": registro.decision,
    }


def _datos_anexo(anexo: Anexo) -> dict[str, Valor]:
    datos = anexo.model_dump(mode="json")
    return {"estado_anexo": datos.pop("estado"), **datos}
