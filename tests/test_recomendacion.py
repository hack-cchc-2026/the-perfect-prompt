from decimal import Decimal

import pytest
from pydantic import ValidationError

from domain.reglas import Cambio, Registro, aplicar_cambio, resumir
from domain.recomendacion import DatosPlazo, ReglasMulta, recomendar
from ejemplo_demo import crear_contrato_demo, crear_trabajos_demo


CAMBIOS_DEMO = {
    "T2": {"precio_unitario": 12_500},
    "T3": {"partida": None, "precio_unitario": 175_000},
    "T5": {"precio_unitario": 48_000},
    "T6": {"precio_unitario": 85_000},
    "T8": {"partida": "3.11.1"},
    "T10": {"cantidad": 4, "precio_unitario": 185_000},
}


def caso_demo(decidir_todos=True):
    contrato = crear_contrato_demo()
    registros = []
    for extraido in crear_trabajos_demo():
        registro = Registro(extraido=extraido)
        if extraido.id in CAMBIOS_DEMO:
            registro = aplicar_cambio(registro, Cambio(**CAMBIOS_DEMO[extraido.id]), contrato.partidas)
        if decidir_todos or extraido.id != "T10":
            registro = aplicar_cambio(registro, Cambio(decision="aprobada"), contrato.partidas)
        registros.append(registro)
    resumen = resumir(registros, contrato.partidas, contrato.total_neto)
    return contrato, registros, resumen


def prueba(plazo, reglas=None, decidir_todos=True):
    contrato, registros, resumen = caso_demo(decidir_todos)
    return recomendar(plazo, reglas, registros, contrato.partidas, resumen)


def parametros_multa():
    return ReglasMulta(
        dias_tramo_inicial=5,
        tasa_tramo_inicial_por_mil=1,
        tasa_desde_sexto_porcentaje=1,
        tope_porcentaje=30,
    )


def test_diez_dias_de_atraso_aplican_dos_tramos_de_multa():
    resultado = prueba(DatosPlazo(dias_agregados=12, holgura=2, ampliacion=0), parametros_multa())

    assert resultado.estado == "no_conviene"
    assert resultado.dias_atraso == 10
    assert resultado.multa.valor == 103_433_729
    assert resultado.utilidad.valor == 2_051_820
    assert resultado.resultado.valor == -101_381_909


def test_ampliacion_de_diez_dias_elimina_la_multa_pero_sigue_condicionada():
    resultado = prueba(DatosPlazo(dias_agregados=12, holgura=2, ampliacion=10), parametros_multa())

    assert (resultado.estado, resultado.dias_atraso, resultado.multa.valor) == (
        "conviene_condiciones",
        0,
        0,
    )
    assert "sujeta a aceptación del mandante" in " ".join(resultado.motivos)


@pytest.mark.parametrize(
    "dias, esperado, estado",
    [(1, 171_207, "conviene_condiciones"), (2, -1_709_407, "no_conviene")],
)
def test_el_resultado_usa_redondeo_de_pesos_al_final(dias, esperado, estado):
    resultado = prueba(DatosPlazo(dias_agregados=dias, holgura=0, ampliacion=0), parametros_multa())

    assert (resultado.resultado.valor, resultado.estado) == (esperado, estado)


def test_si_no_conviene_por_atraso_indica_la_ampliacion_adicional():
    resultado = prueba(DatosPlazo(dias_agregados=12, holgura=2, ampliacion=0), parametros_multa())

    assert resultado.dias_ampliacion_adicional == 10
    assert "10 días" in " ".join(resultado.motivos)


def test_faltan_datos_si_faltan_plazos_reglas_o_decisiones():
    resultado = prueba(DatosPlazo(dias_agregados=12), decidir_todos=False)

    assert resultado.estado == "faltan_datos"
    assert "holgura" in resultado.faltantes
    assert "ampliación de plazo" in resultado.faltantes
    assert "reglas de multa" in resultado.faltantes
    assert "1 trabajo por decidir" in " ".join(resultado.faltantes)


def test_un_trabajo_ya_cubierto_no_cuenta_como_pendiente():
    contrato, registros, resumen = caso_demo()
    registros[0] = aplicar_cambio(registros[0], Cambio(cantidad=0, decision="pendiente"), contrato.partidas)
    resumen = resumir(registros, contrato.partidas, contrato.total_neto)
    resultado = recomendar(
        DatosPlazo(dias_agregados=0, holgura=0, ampliacion=0),
        parametros_multa(),
        registros,
        contrato.partidas,
        resumen,
    )

    assert resultado.estado == "conviene"
    assert not resultado.faltantes


def test_sin_trabajos_aprobados_faltan_datos():
    contrato, registros, resumen = caso_demo()
    registros = [Registro(extraido=r.extraido) for r in registros]
    resumen = resumir(registros, contrato.partidas, contrato.total_neto)
    resultado = recomendar(
        DatosPlazo(dias_agregados=0, holgura=0, ampliacion=0),
        parametros_multa(),
        registros,
        contrato.partidas,
        resumen,
    )

    assert resultado.estado == "faltan_datos"
    assert "ningún trabajo aprobado" in " ".join(resultado.faltantes)


def test_tope_de_multa_se_aplica_al_total_neto_del_contrato():
    contrato, registros, resumen = caso_demo()
    resultado = recomendar(
        DatosPlazo(dias_agregados=1000, holgura=0, ampliacion=0),
        parametros_multa(),
        registros,
        contrato.partidas,
        resumen,
    )

    assert resultado.multa.valor == 564_183_978
    assert "30 %" in resultado.multa.origen


def test_superar_el_tope_de_aumento_no_conviene_aunque_el_resultado_sea_positivo():
    contrato, registros, _ = caso_demo()
    resumen = resumir(registros, contrato.partidas, 20_000_000)
    resultado = recomendar(
        DatosPlazo(dias_agregados=0, holgura=0, ampliacion=0),
        parametros_multa(),
        registros,
        contrato.partidas,
        resumen,
    )

    assert resultado.estado == "no_conviene"
    assert resultado.resultado.valor > 0
    assert any("tope de aumento" in motivo for motivo in resultado.motivos)


def test_el_sustento_identifica_el_origen_de_cada_cifra():
    resultado = prueba(DatosPlazo(dias_agregados=3, holgura=2, ampliacion=0), parametros_multa())

    for metrica in (
        resultado.utilidad,
        resultado.multa,
        resultado.resultado,
        resultado.porcentaje_contrato,
        resultado.tope_aumento,
    ):
        assert metrica.origen


def test_origen_de_utilidad_muestra_el_porcentaje_del_contrato():
    contrato, registros, _ = caso_demo()
    resumen = resumir(
        registros,
        contrato.partidas,
        contrato.total_neto,
        gastos_generales_porcentaje=Decimal("12.5"),
        utilidades_porcentaje=Decimal("7.25"),
    )
    resultado = recomendar(
        DatosPlazo(),
        None,
        registros,
        contrato.partidas,
        resumen,
    )

    assert resultado.utilidad.origen == "Presupuesto: 7,25 % del costo directo aprobado."


@pytest.mark.parametrize("campo", ["dias_agregados", "holgura", "ampliacion"])
@pytest.mark.parametrize("valor", [-1, 1.5, "2"])
def test_datos_de_plazo_son_enteros_no_negativos(campo, valor):
    with pytest.raises(ValidationError):
        DatosPlazo(**{campo: valor})
