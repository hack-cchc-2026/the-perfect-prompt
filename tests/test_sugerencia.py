import pytest

from domain.modelos import TrabajoExtraido
from domain.reglas import Registro
from domain.sugerencia import sugerir_plazo
from test_recomendacion import caso_demo


def test_demo_con_los_nueve_trabajos_aprobados_suma_13_dias():
    contrato, registros, _ = caso_demo()
    sugerencia = sugerir_plazo(registros, contrato.partidas)
    assert sugerencia.dias_agregados.valor == 13
    assert "rendimiento" in sugerencia.dias_agregados.origen.lower()
    assert len(sugerencia.detalle) == 9
    # El proyector no tiene cantidad: no se estima y se dice por qué.
    assert any("Proyector" in texto for texto in sugerencia.no_estimados)


def test_sin_programa_la_holgura_es_cero_y_lo_dice():
    contrato, registros, _ = caso_demo()
    sugerencia = sugerir_plazo(registros, contrato.partidas)
    assert sugerencia.holgura.valor == 0
    assert "programa" in sugerencia.holgura.origen.lower()


def test_la_ampliacion_cubre_lo_que_la_holgura_no():
    contrato, registros, _ = caso_demo()
    sin_holgura = sugerir_plazo(registros, contrato.partidas)
    con_holgura = sugerir_plazo(registros, contrato.partidas, holgura=5)
    assert sin_holgura.ampliacion.valor == 13
    assert con_holgura.holgura.valor == 5
    assert con_holgura.ampliacion.valor == 8


def test_con_holgura_de_sobra_no_se_pide_ampliacion():
    contrato, registros, _ = caso_demo()
    assert sugerir_plazo(registros, contrato.partidas, holgura=40).ampliacion.valor == 0


def test_solo_cuentan_los_trabajos_aprobados():
    contrato, registros, _ = caso_demo()
    pendientes = [r.model_copy(update={"decision": "pendiente"}) for r in registros]
    sugerencia = sugerir_plazo(pendientes, contrato.partidas)
    assert sugerencia.dias_agregados.valor is None
    assert sugerencia.ampliacion.valor is None
    assert "aprobado" in sugerencia.dias_agregados.origen


def test_un_trabajo_sin_rendimiento_conocido_no_se_inventa():
    contrato, registros, _ = caso_demo()
    raro = Registro(
        extraido=TrabajoExtraido(
            id="X", descripcion="Instalación de ascensor", unidad="glb", cantidad=1, tipo_cantidad="adicional",
            motivo="", partida=None,
        ),
        correccion={"cantidad": 1, "unidad": "glb", "precio_unitario": 1_000_000},
        decision="aprobada",
    )
    base = sugerir_plazo(registros, contrato.partidas)
    con_raro = sugerir_plazo([*registros, raro], contrato.partidas)
    assert con_raro.dias_agregados.valor == base.dias_agregados.valor
    assert any("ascensor" in texto for texto in con_raro.no_estimados)


@pytest.mark.parametrize("holgura", [-1])
def test_la_holgura_no_puede_ser_negativa(holgura):
    contrato, registros, _ = caso_demo()
    with pytest.raises(ValueError):
        sugerir_plazo(registros, contrato.partidas, holgura=holgura)
