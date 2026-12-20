"""La propuesta de plazo viaja en la respuesta del análisis, por HTTP."""

from test_rutas_ejecucion import cliente, consultar, corregir  # noqa: F401


def aprobar_todo(cliente):
    for trabajo in consultar(cliente)["trabajos"]:
        if trabajo["id"] in ("T1", "T4", "T7", "T9"):
            corregir(cliente, trabajo["id"], decision="aprobada")


def test_sin_trabajos_aprobados_no_hay_dias_que_proponer(cliente):
    sugerencia = consultar(cliente)["sugerencia"]
    assert sugerencia["dias_agregados"]["valor"] is None
    assert sugerencia["holgura"]["valor"] == 0


def test_con_trabajos_aprobados_propone_dias_y_ampliacion(cliente):
    aprobar_todo(cliente)
    sugerencia = consultar(cliente)["sugerencia"]
    assert sugerencia["dias_agregados"]["valor"] == 4
    assert sugerencia["ampliacion"]["valor"] == 4
    assert len(sugerencia["detalle"]) == 4


def test_la_propuesta_no_toca_el_plazo_guardado(cliente):
    aprobar_todo(cliente)
    assert consultar(cliente)["plazo"] == {"dias_agregados": None, "holgura": None, "ampliacion": None}


def test_la_holgura_ingresada_baja_la_ampliacion_propuesta(cliente):
    aprobar_todo(cliente)
    cliente.patch("/analisis/a1/plazo", json={"holgura": 3})
    sugerencia = consultar(cliente)["sugerencia"]
    assert sugerencia["holgura"]["valor"] == 3
    assert sugerencia["ampliacion"]["valor"] == 1
