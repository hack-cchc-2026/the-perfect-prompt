from decimal import Decimal

import pytest
from pydantic import ValidationError

from domain.modelos import Cita, Duda, Partida, TrabajoExtraido
from domain.reglas import (
    Cambio,
    CambioInvalido,
    Registro,
    aplicar_cambio,
    calcular,
    resumir,
)

MUROS = Partida(codigo="1", descripcion="Pintura de muros", unidad="m²", cantidad=50, precio_unitario=4500)
CORNISAS = Partida(codigo="2", descripcion="Cornisas", unidad="ml", cantidad=10, precio_unitario=2000)
PARTIDAS = [MUROS, CORNISAS]

CALCE = Duda(tipo="calce", texto="Calce dudoso.")
CANTIDAD = Duda(tipo="cantidad", texto="Disminuye el trabajo.")
CITA = Duda(tipo="cita", texto="La cita no está en el documento.")


def registro(**datos) -> Registro:
    base = dict(
        id="t1",
        descripcion="Pintar muros",
        partida="1",
        cantidad=100,
        unidad="m²",
        tipo_cantidad="total",
        motivo="Calza con muros.",
        citas=[Cita(documento="Petición", fragmento="100 m²")],
    )
    return Registro(extraido=TrabajoExtraido(**(base | datos)))


def cambiar(r: Registro, **datos) -> Registro:
    return aplicar_cambio(r, Cambio(**datos), PARTIDAS)


# Tabla de reglas de la spec


@pytest.mark.parametrize("cantidad", [30, 50])
def test_ya_cubierto(cantidad):
    t = calcular(registro(cantidad=cantidad), PARTIDAS)
    assert (t.clase, t.cantidad_extra, t.monto) == ("ya_cubierto", 0, 0)


def test_total_sobre_lo_contratado_cobra_la_diferencia():
    t = calcular(registro(cantidad=100, tipo_cantidad="total"), PARTIDAS)
    assert (t.clase, t.cantidad_extra, t.precio_unitario, t.monto) == ("cantidad_extra", 50, 4500, 225_000)


def test_adicional_cobra_todo_lo_pedido():
    t = calcular(registro(cantidad=100, tipo_cantidad="adicional"), PARTIDAS)
    assert (t.clase, t.cantidad_extra, t.monto) == ("cantidad_extra", 100, 450_000)


def test_adicional_que_cabe_en_el_contrato_se_cobra_completo():
    t = calcular(registro(cantidad=30, tipo_cantidad="adicional"), PARTIDAS)
    assert (t.clase, t.cantidad_extra, t.monto) == ("cantidad_extra", 30, 135_000)


def test_partida_nueva_pide_el_precio():
    t = calcular(registro(partida=None, cantidad=36), PARTIDAS)
    assert (t.clase, t.cantidad_extra, t.monto, t.faltantes) == ("partida_nueva", 36, None, ["precio_unitario"])


@pytest.mark.parametrize(
    "datos",
    [
        {"tipo_cantidad": "ambigua"},
        {"cantidad": None},
        {"cantidad": 0},
        {"unidad": "gl"},
        {"unidad": None},
        {"partida": "no existe"},
        {"citas": []},
        {"dudas": [CALCE]},
        {"dudas": [CITA]},
        {"cantidad": 30, "dudas": [CANTIDAD]},
        {"partida": None, "cantidad": None},
        {"partida": None, "tipo_cantidad": "ambigua"},
    ],
)
def test_requiere_revision_sin_monto(datos):
    t = calcular(registro(**datos), PARTIDAS)
    assert (t.clase, t.cantidad_extra, t.monto) == ("requiere_revision", None, None)


def test_la_revision_explica_la_duda():
    t = calcular(registro(dudas=[CITA]), PARTIDAS)
    assert "La cita no está en el documento." in t.motivo


def test_el_trabajo_conserva_el_capitulo_y_la_pagina_de_la_cita():
    cita = Cita(documento="peticion.pdf", fragmento="100 m²", pagina=3)
    t = calcular(registro(capitulo="Terminaciones", citas=[cita]), PARTIDAS)
    assert (t.capitulo, t.citas) == ("Terminaciones", [cita])


@pytest.mark.parametrize("cantidad", [float("nan"), float("inf")])
def test_la_cantidad_ingresada_debe_ser_un_numero_finito(cantidad):
    with pytest.raises(ValidationError):
        Cambio(cantidad=cantidad)


@pytest.mark.parametrize("unidad", ["m2", "M²", " mt2 "])
def test_la_misma_unidad_escrita_distinto_calza(unidad):
    assert calcular(registro(unidad=unidad), PARTIDAS).clase == "cantidad_extra"


def test_decimales_sin_error_de_punto_flotante():
    partida = Partida(codigo="1", descripcion="x", unidad="m²", cantidad=0.1, precio_unitario=5)
    t = calcular(registro(cantidad=0.4), [partida])
    assert (t.cantidad_extra, t.monto) == (0.3, 2)  # 1,5 pesos sube a 2


# Correcciones de la persona


def test_ingresar_el_precio_de_una_partida_nueva():
    r = cambiar(registro(partida=None, cantidad=36), precio_unitario=14_000)
    t = calcular(r, PARTIDAS)
    assert (t.clase, t.monto, t.faltantes) == ("partida_nueva", 504_000, [])


def test_cambiar_solo_la_partida_recalcula_la_cantidad_extra():
    r = cambiar(registro(partida=None, cantidad=100), partida="1")
    t = calcular(r, PARTIDAS)
    assert (t.clase, t.cantidad_extra, t.monto) == ("cantidad_extra", 50, 225_000)


def test_la_cantidad_ingresada_es_la_adicional_y_resuelve_la_duda():
    r = cambiar(registro(tipo_cantidad="ambigua", dudas=[CANTIDAD, CITA]), cantidad=20)
    t = calcular(r, PARTIDAS)
    assert (t.clase, t.cantidad_extra, t.monto) == ("cantidad_extra", 20, 90_000)


@pytest.mark.parametrize("duda", [CANTIDAD, CITA])
def test_enviar_la_partida_no_resuelve_otras_dudas(duda):
    t = calcular(cambiar(registro(dudas=[CALCE, duda]), partida="1"), PARTIDAS)
    assert (t.clase, t.monto) == ("requiere_revision", None)
    assert duda.texto in t.motivo
    assert CALCE.texto not in t.motivo


def test_confirmar_la_misma_partida_resuelve_el_calce():
    t = calcular(cambiar(registro(dudas=[CALCE]), partida="1"), PARTIDAS)
    assert (t.clase, t.cantidad_extra, t.monto) == ("cantidad_extra", 50, 225_000)


def test_ingresar_solo_la_cantidad_no_resuelve_el_calce():
    r = cambiar(registro(dudas=[CALCE]), cantidad=20)
    assert calcular(r, PARTIDAS).clase == "requiere_revision"
    assert calcular(cambiar(r, partida="1"), PARTIDAS).monto == 90_000


def test_hormigon_parecido_pasa_a_precio_convenido_sin_repetir_la_cantidad():
    g30 = Partida(codigo="2.1.2", descripcion="Hormigón G-30", unidad="m3", cantidad=74, precio_unitario=165_000)
    r = registro(partida="2.1.2", cantidad=9.3, unidad="m3", tipo_cantidad="adicional", dudas=[CALCE])
    r = aplicar_cambio(r, Cambio(partida=None, precio_unitario=175_000), [g30])
    t = calcular(r, [g30])
    assert (t.clase, t.cantidad_extra, t.monto) == ("partida_nueva", 9.3, 1_627_500)


def test_pasar_a_partida_nueva():
    r = cambiar(registro(), partida=None, cantidad=100, precio_unitario=3000)
    t = calcular(r, PARTIDAS)
    assert (t.clase, t.partida, t.monto) == ("partida_nueva", None, 300_000)


def test_cantidad_en_otra_unidad_se_confirma_antes_de_cobrar():
    # La pantalla pedía m² y la persona eligió una partida que se cobra por ml.
    r = cambiar(registro(), partida="2", cantidad=20)
    t = calcular(r, PARTIDAS)
    assert (t.clase, t.unidad, t.monto) == ("requiere_revision", "ml", None)
    t = calcular(cambiar(r, partida="2", cantidad=15), PARTIDAS)
    assert (t.clase, t.monto) == ("cantidad_extra", 30_000)


@pytest.mark.parametrize(
    "cambio",
    [
        {"partida": "no existe"},
        {"cantidad": -1},
        {"partida": None, "cantidad": 0},
        {"partida": None, "precio_unitario": 0},
        {"precio_unitario": 9000},  # con partida, el precio es el del contrato
    ],
)
def test_cambios_invalidos(cambio):
    with pytest.raises(CambioInvalido):
        cambiar(registro(), **cambio)


# Decisión


@pytest.mark.parametrize(
    "datos",
    [{"partida": None}, {"tipo_cantidad": "ambigua"}, {"cantidad": 30}],
    ids=["sin precio", "requiere revisión", "ya cubierto"],
)
def test_no_se_aprueba_lo_que_no_tiene_cobro(datos):
    with pytest.raises(CambioInvalido):
        cambiar(registro(**datos), decision="aprobada")


def test_corregir_un_trabajo_aprobado_lo_deja_pendiente():
    r = cambiar(registro(), decision="aprobada")
    assert r.decision == "aprobada"
    assert cambiar(r, cantidad=10).decision == "pendiente"


def test_el_cambio_no_modifica_el_registro_original():
    r = registro()
    cambiar(r, cantidad=10, decision="aprobada")
    assert r == registro()


# Totales


def test_totales_solo_con_aprobados():
    aprobado = cambiar(registro(), decision="aprobada")
    descartado = cambiar(registro(), decision="descartada")
    resumen = resumir([aprobado, descartado, registro()], PARTIDAS, 10_000_000)
    assert resumen.costo_directo == 225_000
    assert resumen.total_adicionales == 292_500


def test_el_total_del_contrato_es_un_dato_y_no_la_suma_de_partidas():
    resumen = resumir([cambiar(registro(), decision="aprobada")], PARTIDAS, 2_925_000)
    assert (resumen.total_contrato, resumen.porcentaje) == (2_925_000, 10)


def test_sin_aprobados_los_totales_son_cero():
    resumen = resumir([registro()], PARTIDAS, 1_000_000)
    assert (resumen.costo_directo, resumen.total, resumen.garantia_complementaria) == (0, 0, 0)
    assert (resumen.porcentaje, resumen.supera_tope) == (0, False)


def test_contrato_sin_monto_no_tiene_porcentaje_ni_tope():
    resumen = resumir([], [], 0)
    assert (resumen.porcentaje, resumen.supera_tope) == (None, None)


@pytest.mark.parametrize(
    "total_contrato, supera",
    [(1_462_500, False), (1_462_499, True)],  # el anexo neto es de 292.500
    ids=["justo en 20 %", "un peso sobre el tope"],
)
def test_tope_sin_redondear_el_porcentaje(total_contrato, supera):
    resumen = resumir([cambiar(registro(), decision="aprobada")], PARTIDAS, total_contrato)
    assert (resumen.porcentaje, resumen.supera_tope) == (20, supera)


def test_cada_recargo_se_redondea_a_pesos_enteros():
    r = registro(partida=None, cantidad=1, tipo_cantidad="adicional")
    r = cambiar(r, precio_unitario=15, decision="aprobada")
    resumen = resumir([r], PARTIDAS, 1000)
    # 1,5 sube a 2; el IVA es 19 % de 20 = 3,8; la garantía es 5 % de 24 = 1,2
    assert (resumen.gastos_generales, resumen.utilidades, resumen.total_adicionales) == (2, 3, 20)
    assert (resumen.iva, resumen.total, resumen.garantia_complementaria) == (4, 24, 1)


def test_calcula_recargos_con_porcentajes_decimales_del_contrato():
    r = cambiar(registro(partida=None, cantidad=1), precio_unitario=1000, decision="aprobada")

    resumen = resumir(
        [r],
        PARTIDAS,
        10_000,
        gastos_generales_porcentaje=Decimal("12.5"),
        utilidades_porcentaje=Decimal("7.25"),
    )

    assert (resumen.gastos_generales, resumen.utilidades, resumen.total_adicionales) == (125, 73, 1198)
    assert (resumen.gastos_generales_porcentaje, resumen.utilidades_porcentaje) == (
        Decimal("12.5"),
        Decimal("7.25"),
    )


# Caso de la spec: escenario exterior, con las cantidades del presupuesto de la demo.

CONTRATO_DEMO = [
    Partida(codigo=codigo, descripcion=codigo, unidad=unidad, cantidad=cantidad, precio_unitario=precio)
    for codigo, unidad, cantidad, precio in [
        ("1.5.1", "m2", 786, 2800),
        ("2.1.2", "m3", 74, 165_000),
        ("2.1.4", "kg", 1405, 2100),
        ("3.2.1", "m2", 63.5, 24_000),
        ("3.11.1", "ml", 7, 140_000),
        ("4.3.1", "m2", 142, 32_000),
    ]
]

# partida, cantidad, unidad, dudas, clase inicial, lo que ingresa la persona, monto final
TRABAJOS_DEMO = [
    ("1.5.1", 142, "m2", [], "cantidad_extra", {}, 397_600),
    (None, 28, "m2", [], "partida_nueva", {"precio_unitario": 12_500}, 350_000),
    ("2.1.2", 9.3, "m3", [CALCE], "requiere_revision", {"partida": None, "precio_unitario": 175_000}, 1_627_500),
    ("2.1.4", 380, "kg", [], "cantidad_extra", {}, 798_000),
    (None, 36, "m2", [], "partida_nueva", {"precio_unitario": 48_000}, 1_728_000),
    (None, 26, "m2", [], "partida_nueva", {"precio_unitario": 85_000}, 2_210_000),
    ("3.2.1", 19, "m2", [], "cantidad_extra", {}, 456_000),
    ("3.11.1", 11.2, "ml", [CALCE], "requiere_revision", {"partida": "3.11.1"}, 1_568_000),
    ("4.3.1", 12, "m2", [], "cantidad_extra", {}, 384_000),
    (None, None, "Unid", [], "requiere_revision", {"cantidad": 4, "precio_unitario": 185_000}, 740_000),
]


def test_caso_de_la_demo():
    registros = []
    for partida, cantidad, unidad, dudas, clase, cambio, monto in TRABAJOS_DEMO:
        tipo = "ambigua" if cantidad is None else "adicional"
        r = registro(partida=partida, cantidad=cantidad, unidad=unidad, tipo_cantidad=tipo, dudas=dudas)
        assert calcular(r, CONTRATO_DEMO).clase == clase
        r = aplicar_cambio(r, Cambio(**cambio, decision="aprobada"), CONTRATO_DEMO)
        assert calcular(r, CONTRATO_DEMO).monto == monto
        registros.append(r)

    assert resumir(registros, CONTRATO_DEMO, 1_880_613_260).model_dump() == {
        "total_contrato": 1_880_613_260,
        "costo_directo": 10_259_100,
        "gastos_generales": 1_025_910,
        "utilidades": 2_051_820,
        "gastos_generales_porcentaje": Decimal("10"),
        "utilidades_porcentaje": Decimal("20"),
        "total_adicionales": 13_336_830,
        "iva": 2_533_998,
        "total": 15_870_828,
        "porcentaje": 0.71,
        "supera_tope": False,
        "garantia_complementaria": 793_541,
    }
