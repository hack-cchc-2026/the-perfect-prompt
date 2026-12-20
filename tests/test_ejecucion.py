"""Parte del presupuesto que ejecutan terceros, sin red ni base."""

import pytest

from domain.ejecucion import repartir_ejecucion
from domain.modelos import Cita, Partida, TrabajoExtraido
from domain.reglas import Registro

PARTIDAS = [Partida(codigo="1", descripcion="Pintura", unidad="m2", cantidad=50, precio_unitario=1000)]


def registro(cantidad=1, decision="aprobada", subcontratado=False, **datos) -> Registro:
    base = dict(
        id="T1",
        descripcion="Pintar",
        partida="1",
        cantidad=cantidad,
        unidad="m2",
        tipo_cantidad="adicional",
        motivo="Calza.",
        citas=[Cita(documento="peticion", fragmento="m2")],
    )
    return Registro(extraido=TrabajoExtraido(**(base | datos)), decision=decision, subcontratado=subcontratado)


def porcentajes(*registros) -> tuple:
    e = repartir_ejecucion(registros, PARTIDAS)
    return e.propio_porcentaje, e.subcontratado_porcentaje


def test_reparte_el_costo_directo_aprobado_y_avisa_que_hay_que_confirmar():
    ejecucion = repartir_ejecucion([registro(3), registro(1, subcontratado=True)], PARTIDAS)
    assert (ejecucion.propio_porcentaje, ejecucion.subcontratado_porcentaje) == (75, 25)
    assert "precio y plazo" in ejecucion.aviso
    assert "antes de comprometerte" in ejecucion.aviso


def test_sin_subcontratados_aprobados_no_hay_aviso():
    ejecucion = repartir_ejecucion([registro(3), registro(1, "pendiente", subcontratado=True)], PARTIDAS)
    assert (ejecucion.propio_porcentaje, ejecucion.subcontratado_porcentaje) == (100, 0)
    assert ejecucion.aviso is None


@pytest.mark.parametrize(
    "registros",
    [
        [],
        [registro(decision="pendiente"), registro(decision="descartada", subcontratado=True)],
        [registro(cantidad=None, subcontratado=True)],
    ],
    ids=["sin trabajos", "ninguno aprobado", "aprobado sin monto"],
)
def test_sin_aprobados_con_monto_no_hay_porcentajes(registros):
    assert repartir_ejecucion(registros, PARTIDAS) is None


def test_los_porcentajes_redondeados_suman_cien():
    assert porcentajes(registro(2), registro(1, subcontratado=True)) == (66.67, 33.33)
    assert porcentajes(registro(1), registro(2, subcontratado=True)) == (33.33, 66.67)
    assert porcentajes(registro(1), registro(1, subcontratado=True)) == (50, 50)


def test_una_parte_minima_no_aparece_como_cero_ni_la_otra_como_cien():
    assert porcentajes(registro(1_000_000), registro(1, subcontratado=True)) == (99.99, 0.01)
    assert porcentajes(registro(1), registro(1_000_000, subcontratado=True)) == (0.01, 99.99)


def test_todo_subcontratado():
    assert porcentajes(registro(subcontratado=True)) == (0, 100)
