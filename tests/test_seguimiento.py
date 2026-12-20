"""Estado del anexo e historial de correcciones, sin red ni base."""

from datetime import date, datetime, timezone

import pytest

from domain.modelos import Cita, Duda, Partida, TrabajoExtraido
from domain.reglas import Cambio, CambioInvalido, Registro, calcular
from domain.seguimiento import (
    Anexo,
    AnexoAprobado,
    CambioAnexo,
    Seguimiento,
    cambiar_anexo,
    corregir_trabajo,
)

PARTIDAS = [
    Partida(codigo="1", descripcion="Pintura", unidad="m2", cantidad=50, precio_unitario=4500),
    Partida(codigo="2", descripcion="Cornisas", unidad="m2", cantidad=10, precio_unitario=2000),
]
AHORA = datetime(2026, 12, 19, 15, 30, tzinfo=timezone.utc)
DOCUMENTO = {"documento_numero": "ORD-12", "documento_fecha": "2026-12-18"}


def registro(decision="pendiente", **datos) -> Registro:
    base = dict(
        id="T1",
        descripcion="Pintar",
        partida="1",
        cantidad=10,
        unidad="m2",
        tipo_cantidad="adicional",
        motivo="Calza.",
        citas=[Cita(documento="peticion", fragmento="10 m2")],
    )
    return Registro(extraido=TrabajoExtraido(**(base | datos)), decision=decision)


def seguimiento(estado="pendiente") -> Seguimiento:
    return Seguimiento(anexo=Anexo(estado=estado, **(DOCUMENTO if estado == "aprobado" else {})))


def corregir(r: Registro, seg: Seguimiento | None = None, **cambio):
    return corregir_trabajo(seg or seguimiento(), r, Cambio(**cambio), PARTIDAS, AHORA)


def cambiar(seg: Seguimiento, registros=None, **cambio) -> Seguimiento:
    registros = [registro("aprobada")] if registros is None else registros
    return cambiar_anexo(seg, CambioAnexo(**cambio), registros, PARTIDAS, AHORA)


def entradas(seg: Seguimiento) -> list[tuple]:
    return [(e.trabajo_id, e.campo, e.valor_anterior, e.valor_nuevo) for e in seg.historial]


# Historial de los trabajos


def test_la_primera_correccion_parte_de_lo_extraido_y_la_siguiente_de_lo_corregido():
    r, seg = corregir(registro(), cantidad=12)
    r, seg = corregir(r, seg, cantidad=15)
    assert entradas(seg) == [("T1", "cantidad", 10, 12), ("T1", "cantidad", 12, 15)]
    assert seg.historial[0].fecha == AHORA
    assert r.correccion.cantidad == 15


def test_enviar_lo_mismo_no_deja_entradas():
    _, seg = corregir(registro(), cantidad=10, partida="1", decision="pendiente")
    assert seg.historial == []


@pytest.mark.parametrize(
    "datos, cambio, esperado",
    [
        ({"dudas": [Duda(tipo="calce", texto="Parecido.")]}, {"partida": "1"}, ("partida", "1", "1")),
        ({"tipo_cantidad": "ambigua"}, {"cantidad": 10}, ("cantidad", 10, 10)),
        ({"unidad": "kg"}, {"cantidad": 10}, ("cantidad", 10, 10)),
        ({"cantidad": 100, "tipo_cantidad": "total"}, {"cantidad": 100}, ("cantidad", 100, 100)),
    ],
    ids=["calce dudoso", "cantidad ambigua", "otra unidad", "total como adicional"],
)
def test_confirmar_el_mismo_valor_se_registra_si_cambia_el_resultado(datos, cambio, esperado):
    _, seg = corregir(registro(**datos), **cambio)
    assert entradas(seg) == [("T1", *esperado)]


def test_confirmar_el_calce_de_un_total_no_registra_una_cantidad_que_nadie_ingreso():
    duda = Duda(tipo="calce", texto="Parecido.")
    _, seg = corregir(registro(cantidad=100, tipo_cantidad="total", dudas=[duda]), partida="1")
    assert entradas(seg) == [("T1", "partida", "1", "1")]


def test_cambiar_de_item_registra_tambien_el_precio_vigente():
    _, seg = corregir(registro(), partida=None, precio_unitario=5000)
    assert entradas(seg) == [("T1", "partida", "1", None), ("T1", "precio_unitario", 4500, 5000)]


def test_la_decision_que_vuelve_sola_a_pendiente_queda_registrada():
    _, seg = corregir(registro("aprobada"), cantidad=12)
    assert entradas(seg) == [("T1", "cantidad", 10, 12), ("T1", "decision", "aprobada", "pendiente")]


def test_un_cambio_invalido_no_toca_el_seguimiento():
    seg = seguimiento()
    with pytest.raises(CambioInvalido):
        corregir(registro(), seg, cantidad=-1)
    assert seg == seguimiento()


# Trabajos según el estado del anexo


def test_con_el_anexo_aprobado_no_se_corrige():
    with pytest.raises(AnexoAprobado, match="pendiente"):
        corregir(registro(), seguimiento("aprobado"), cantidad=12)


def test_corregir_un_anexo_rechazado_lo_deja_pendiente():
    _, seg = corregir(registro(), seguimiento("rechazado"), cantidad=12)
    assert seg.anexo == Anexo()
    assert entradas(seg) == [("T1", "cantidad", 10, 12), (None, "estado_anexo", "rechazado", "pendiente")]


def test_confirmar_el_calce_de_un_anexo_rechazado_tambien_cuenta():
    """El ítem es el mismo, pero el trabajo deja de requerir revisión."""
    dudoso = registro(dudas=[Duda(tipo="calce", texto="Dudoso.")])
    _, seg = corregir(dudoso, seguimiento("rechazado"), partida="1")
    assert seg.anexo.estado == "pendiente"


def test_un_cambio_sin_efecto_no_saca_al_anexo_de_rechazado():
    _, seg = corregir(registro(), seguimiento("rechazado"), decision="pendiente")
    assert seg == seguimiento("rechazado")


# Trabajo propio o subcontratado


def test_marcar_subcontratado_se_registra_y_no_cambia_la_decision_ni_los_montos():
    antes = registro("aprobada")
    despues, seg = corregir(antes, subcontratado=True)
    assert despues.subcontratado is True
    assert calcular(despues, PARTIDAS).model_dump(exclude={"subcontratado"}) == calcular(antes, PARTIDAS).model_dump(
        exclude={"subcontratado"}
    )
    assert entradas(seg) == [("T1", "subcontratado", False, True)]
    assert Seguimiento.model_validate_json(seg.model_dump_json()).historial[0].valor_nuevo is True


def test_otro_cambio_conserva_la_marca():
    r, _ = corregir(registro(), subcontratado=True)
    r, seg = corregir(r, cantidad=12)
    assert r.subcontratado is True
    assert entradas(seg) == [("T1", "cantidad", 10, 12)]


def test_marcar_no_saca_al_presupuesto_de_rechazado():
    """Quién ejecuta es un dato interno: el presupuesto que vio el mandante no cambia."""
    r, seg = corregir(registro(), seguimiento("rechazado"), subcontratado=True)
    assert r.subcontratado is True
    assert seg.anexo == seguimiento("rechazado").anexo


def test_con_el_presupuesto_aprobado_no_se_marca():
    with pytest.raises(AnexoAprobado):
        corregir(registro(), seguimiento("aprobado"), subcontratado=True)


# Estado del anexo


def test_aprobar_guarda_el_documento_del_mandante():
    seg = cambiar(seguimiento(), estado="aprobado", documento_numero="  ORD-12 ", documento_fecha="2026-12-18")
    assert seg.anexo == Anexo(estado="aprobado", documento_numero="ORD-12", documento_fecha=date(2026, 12, 18))
    assert entradas(seg) == [
        (None, "estado_anexo", "pendiente", "aprobado"),
        (None, "documento_numero", None, "ORD-12"),
        (None, "documento_fecha", None, "2026-12-18"),
    ]


@pytest.mark.parametrize(
    "documento, texto",
    [
        ({}, "número y la fecha"),
        ({"documento_numero": "  ", "documento_fecha": "2026-12-18"}, "el número"),
        ({"documento_numero": "ORD-12"}, "la fecha"),
    ],
)
def test_aprobar_exige_el_documento(documento, texto):
    with pytest.raises(CambioInvalido, match=texto):
        cambiar(seguimiento(), estado="aprobado", **documento)


@pytest.mark.parametrize(
    "registros",
    [[], [registro()], [registro("descartada")], [registro("aprobada", cantidad=None)]],
    ids=["sin trabajos", "pendiente", "descartado", "aprobado sin monto"],
)
def test_aprobar_exige_un_trabajo_aprobado_con_monto(registros):
    with pytest.raises(CambioInvalido, match="al menos un trabajo"):
        cambiar(seguimiento(), registros, estado="aprobado", **DOCUMENTO)


@pytest.mark.parametrize("estado", ["pendiente", "rechazado"])
def test_dejar_de_estar_aprobado_borra_el_documento(estado):
    seg = cambiar(seguimiento("aprobado"), estado=estado, **DOCUMENTO)
    assert seg.anexo == Anexo(estado=estado)
    assert (None, "documento_numero", "ORD-12", None) in entradas(seg)


def test_repetir_el_estado_no_deja_entradas():
    assert cambiar(seguimiento(), [], estado="pendiente") == seguimiento()
