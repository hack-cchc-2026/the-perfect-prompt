import pytest

from domain.modelos_provisorios import Cita, Duda, Partida, TrabajoExtraido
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
    resumen = resumir([aprobado, descartado, registro()], PARTIDAS)
    assert resumen.total_contrato == 245_000
    assert resumen.total_adicionales == 225_000
    assert resumen.porcentaje == pytest.approx(91.84)


def test_contrato_sin_monto_no_tiene_porcentaje():
    assert resumir([], []).porcentaje is None


def test_caso_de_la_demo():
    partidas = [
        Partida(codigo="2.10.1", descripcion="Empaste", unidad="m²", cantidad=1176, precio_unitario=6500),
        Partida(codigo="3.12.1.1", descripcion="Látex", unidad="m²", cantidad=801, precio_unitario=5500),
        Partida(codigo="3.12.2.2", descripcion="Esmalte al agua", unidad="m²", cantidad=1176, precio_unitario=4500),
        Partida(codigo="3.12.2.4", descripcion="Esmalte sintético", unidad="m²", cantidad=120, precio_unitario=5500),
    ]
    registros = [
        registro(partida="3.12.2.4", cantidad=240),
        registro(partida=None, cantidad=36),
        registro(partida="3.12.1.1", cantidad=140),
        registro(partida=None, cantidad=None, unidad=None, tipo_cantidad="ambigua"),
    ]
    assert [calcular(r, partidas).clase for r in registros] == [
        "cantidad_extra",
        "partida_nueva",
        "ya_cubierto",
        "requiere_revision",
    ]
    registros[0] = aplicar_cambio(registros[0], Cambio(decision="aprobada"), partidas)
    registros[1] = aplicar_cambio(registros[1], Cambio(precio_unitario=14_000, decision="aprobada"), partidas)
    resumen = resumir(registros, partidas)
    assert (resumen.total_contrato, resumen.total_adicionales) == (18_001_500, 1_164_000)
    assert round(resumen.porcentaje, 1) == 6.5
