"""Reglas de clasificación y cálculo. Código puro: sin modelo, sin red y sin guardado.

`calcular` deriva el trabajo completo desde lo extraído y lo que corrigió la persona,
así que nunca hay montos guardados que puedan quedar desactualizados.
"""

from collections.abc import Iterable
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict

from domain.modelos import Cita, Duda, Partida, TrabajoExtraido

Clase = Literal["ya_cubierto", "cantidad_extra", "partida_nueva", "requiere_revision"]
Decision = Literal["pendiente", "aprobada", "descartada"]

# Porcentajes del presupuesto y de las bases (puntos 15.2, 29 y 30), si no se leen de los documentos.
GASTOS_GENERALES = 10
UTILIDADES = 20
IVA = 19
TOPE_AUMENTO = 20
GARANTIA = 5


class CambioInvalido(ValueError):
    """El mensaje se muestra a la persona."""


class Cambio(BaseModel):
    """Cuerpo del PATCH. `cantidad` es la adicional; `partida` nula es partida nueva.

    `subcontratado` dice quién ejecuta: no toca la decisión ni los montos.
    """

    model_config = ConfigDict(allow_inf_nan=False)

    decision: Decision | None = None
    partida: str | None = None
    cantidad: float | None = None
    precio_unitario: int | None = None
    subcontratado: bool | None = None


class Correccion(BaseModel):
    """Lo que ingresó la persona; manda sobre lo extraído."""

    cambia_partida: bool = False
    partida: str | None = None
    cantidad: float | None = None
    # Unidad que se mostraba al ingresar la cantidad.
    unidad: str | None = None
    precio_unitario: int | None = None


class Registro(BaseModel):
    """Lo que se guarda de cada trabajo."""

    extraido: TrabajoExtraido
    correccion: Correccion = Correccion()
    decision: Decision = "pendiente"
    # Los análisis antiguos no traen la clave y quedan como trabajo propio.
    subcontratado: bool = False


class Trabajo(BaseModel):
    """Trabajo como lo entrega la API."""

    id: str
    descripcion: str
    capitulo: str | None
    clase: Clase
    motivo: str
    partida: str | None
    cantidad_pedida: float | None
    cantidad_extra: float | None
    unidad: str | None
    precio_unitario: int | None
    monto: int | None
    citas: list[Cita]
    faltantes: list[str]
    decision: Decision
    subcontratado: bool


class Resumen(BaseModel):
    """`total_contrato` y `total_adicionales` son totales netos, sin IVA."""

    total_contrato: int
    costo_directo: int
    gastos_generales: int
    utilidades: int
    gastos_generales_porcentaje: Decimal
    utilidades_porcentaje: Decimal
    total_adicionales: int
    iva: int
    total: int
    porcentaje: float | None
    supera_tope: bool | None
    garantia_complementaria: int | None


def calcular(registro: Registro, partidas: Iterable[Partida]) -> Trabajo:
    e, c = registro.extraido, registro.correccion
    codigo = c.partida if c.cambia_partida else e.partida
    partida = _buscar(codigo, partidas)
    cantidad = c.cantidad if c.cantidad is not None else e.cantidad

    revisar: list[str] = []
    if codigo is not None and partida is None:
        revisar.append(f"El presupuesto del contrato no tiene el ítem {codigo}.")
    revisar += [d.texto for d in e.dudas if _sigue_abierta(d, c)]
    if c.cantidad is None:
        if not e.citas:
            revisar.append("No hay una cita que respalde el trabajo.")
        if cantidad is None or cantidad <= 0:
            revisar.append("La solicitud no indica una cantidad válida.")
        elif e.tipo_cantidad == "ambigua":
            revisar.append("No está claro si la cantidad es el total o lo que se agrega.")

    # Sin unidad a la vista, la persona escribe la cantidad en la unidad de la partida.
    unidad = e.unidad if c.cantidad is None else c.unidad or (partida.unidad if partida else None)
    if partida and _normalizar(unidad) != _normalizar(partida.unidad):
        revisar.append(f"La cantidad está en {unidad or 'una unidad sin indicar'} y el presupuesto del contrato usa {partida.unidad}.")

    trabajo = Trabajo(
        id=e.id,
        descripcion=e.descripcion,
        capitulo=e.capitulo,
        clase="requiere_revision",
        motivo=" ".join([e.motivo, *revisar]),
        partida=partida.codigo if partida else None,
        cantidad_pedida=e.cantidad,
        cantidad_extra=None,
        unidad=partida.unidad if partida else unidad,
        precio_unitario=partida.precio_unitario if partida else c.precio_unitario,
        monto=None,
        citas=e.citas,
        faltantes=[],
        decision=registro.decision,
        subcontratado=registro.subcontratado,
    )
    if trabajo.precio_unitario is None:
        trabajo.faltantes.append("precio_unitario")
    if revisar:
        if c.cantidad is None and (not cantidad or cantidad <= 0 or e.tipo_cantidad == "ambigua"):
            trabajo.faltantes.insert(0, "cantidad")
        return trabajo

    extra = Decimal(str(cantidad))
    if partida and c.cantidad is None and e.tipo_cantidad == "total":
        extra = max(extra - Decimal(str(partida.cantidad)), Decimal(0))
    trabajo.cantidad_extra = float(extra)
    if trabajo.precio_unitario is not None:
        trabajo.monto = _pesos(extra * trabajo.precio_unitario)
    if partida is None:
        trabajo.clase = "partida_nueva"
    else:
        trabajo.clase = "cantidad_extra" if extra > 0 else "ya_cubierto"
    return trabajo


def aplicar_cambio(registro: Registro, cambio: Cambio, partidas: Iterable[Partida]) -> Registro:
    """Devuelve un registro nuevo. Corregir datos deja el trabajo pendiente; marcar quién ejecuta, no."""
    partidas = list(partidas)
    nuevo = registro.model_copy(deep=True)
    c = nuevo.correccion
    cambia_partida = "partida" in cambio.model_fields_set

    if cambia_partida:
        if cambio.partida is not None and _buscar(cambio.partida, partidas) is None:
            raise CambioInvalido(f"El presupuesto del contrato no tiene el ítem {cambio.partida}.")
        c.cambia_partida, c.partida = True, cambio.partida
    codigo = c.partida if c.cambia_partida else nuevo.extraido.partida

    if cambio.cantidad is not None:
        if cambio.cantidad < 0 or (cambio.cantidad == 0 and codigo is None):
            raise CambioInvalido("La cantidad debe ser mayor que cero.")
        c.cantidad = cambio.cantidad
        c.unidad = calcular(registro, partidas).unidad

    if cambio.precio_unitario is not None:
        if codigo is not None:
            raise CambioInvalido("El precio de un ítem del presupuesto del contrato no se puede cambiar.")
        if cambio.precio_unitario <= 0:
            raise CambioInvalido("El precio debe ser mayor que cero.")
        c.precio_unitario = cambio.precio_unitario

    if cambia_partida or cambio.cantidad is not None or cambio.precio_unitario is not None:
        nuevo.decision = "pendiente"
    if cambio.subcontratado is not None:
        nuevo.subcontratado = cambio.subcontratado
    if cambio.decision is not None:
        nuevo.decision = cambio.decision
        if cambio.decision == "aprobada" and not calcular(nuevo, partidas).monto:
            raise CambioInvalido("No se puede aprobar un trabajo sin monto. Completa sus datos primero.")
    return nuevo


def resumir(
    registros: Iterable[Registro],
    partidas: Iterable[Partida],
    total_contrato: int,
    gastos_generales_porcentaje: Decimal | int | float = GASTOS_GENERALES,
    utilidades_porcentaje: Decimal | int | float = UTILIDADES,
    tope: Decimal | int | None = TOPE_AUMENTO,
    garantia: Decimal | int | None = GARANTIA,
) -> Resumen:
    """Suma solo lo aprobado. `total_contrato` es el total neto leído de la planilla.

    Un `tope` o una `garantia` nulos no se encontraron en las bases: lo que depende de ellos queda nulo.
    """
    partidas = list(partidas)
    costo_directo = sum(calcular(r, partidas).monto or 0 for r in registros if r.decision == "aprobada")
    gastos_generales_porcentaje = Decimal(str(gastos_generales_porcentaje))
    utilidades_porcentaje = Decimal(str(utilidades_porcentaje))
    gastos_generales = _porcentaje_de(costo_directo, gastos_generales_porcentaje)
    utilidades = _porcentaje_de(costo_directo, utilidades_porcentaje)
    neto = costo_directo + gastos_generales + utilidades
    iva = _porcentaje_de(neto, IVA)
    total = neto + iva
    return Resumen(
        total_contrato=total_contrato,
        costo_directo=costo_directo,
        gastos_generales=gastos_generales,
        utilidades=utilidades,
        gastos_generales_porcentaje=gastos_generales_porcentaje,
        utilidades_porcentaje=utilidades_porcentaje,
        total_adicionales=neto,
        iva=iva,
        total=total,
        porcentaje=round(neto / total_contrato * 100, 2) if total_contrato else None,
        # Con enteros: el porcentaje redondeado puede decir 20 y estar sobre el tope.
        supera_tope=neto * 100 > total_contrato * tope if total_contrato and tope is not None else None,
        garantia_complementaria=None if garantia is None else _porcentaje_de(total, garantia),
    )


def _sigue_abierta(duda: Duda, correccion: Correccion) -> bool:
    """El calce se resuelve al enviar la partida, aunque sea la misma; lo demás, con la cantidad."""
    if duda.tipo == "calce":
        return not correccion.cambia_partida
    return correccion.cantidad is None


def _buscar(codigo: str | None, partidas: Iterable[Partida]) -> Partida | None:
    return next((p for p in partidas if p.codigo == codigo), None)


def _porcentaje_de(monto: int, porcentaje: Decimal | int | float) -> int:
    return _pesos(Decimal(monto) * Decimal(str(porcentaje)) / 100)


def _pesos(monto: Decimal) -> int:
    return int(monto.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def _normalizar(unidad: str | None) -> str:
    u = (unidad or "").strip().lower().rstrip(".").replace("²", "2").replace("³", "3")
    return {"mt2": "m2", "mts2": "m2", "mt3": "m3", "mts3": "m3", "m": "ml", "mt": "ml", "un": "u", "und": "u"}.get(u, u)
