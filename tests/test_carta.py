import re
from io import BytesIO
from zipfile import ZipFile

import pytest
from docx import Document
from docx.enum.text import WD_COLOR_INDEX
from lxml import etree

from app import persistencia
from domain.modelos import Cita, Duda, Partida
from domain.recomendacion import DatosPlazo
from domain.reglas import Cambio, aplicar_cambio
from output.anexo import SinTrabajosAprobados
from output.carta import generar_carta
from test_anexo import caso_demo, cliente, contrato, registro  # noqa: F401

TIPO_WORD = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
SIN_PLAZO = DatosPlazo()
INTERNOS = ["utilidad", "gastos generales", "multa", "holgura", "atraso", "subcontrat", "recomendaci", "conviene"]


def texto_de(datos: bytes) -> str:
    """Todo el texto de la carta, en orden, con las tablas como filas separadas por " | "."""
    lineas = []
    for bloque in Document(BytesIO(datos)).iter_inner_content():
        if hasattr(bloque, "rows"):
            lineas += [" | ".join(c.text for c in fila.cells) for fila in bloque.rows]
        else:
            lineas.append(bloque.text)
    return "\n".join(lineas)


def carta(*registros, plazo=SIN_PLAZO, **datos) -> str:
    return texto_de(generar_carta(contrato(**datos), registros, plazo))


def pendiente(n, **datos):
    return registro(n, precio=None, decision="pendiente", **datos)


# Contenido


def test_caso_de_la_demo(caso_demo):  # noqa: F811
    texto = texto_de(generar_carta(*caso_demo, DatosPlazo(dias_agregados=20, holgura=5, ampliacion=15)))
    assert "Centro cultural - DEMO SIMULADA" in texto
    assert "Total neto | $13.336.830" in texto
    assert "Total con IVA (19 %) | $15.870.828" in texto
    assert "15 días corridos" in texto
    assert "Demolición de pavimento existente | m2 | 28 | $12.500" in texto
    assert "Proyector LED 150 W | Unid | 4 | $185.000" in texto


def test_usa_los_porcentajes_del_contrato():
    # 100.000 + 5 % + 15 % = 120.000; con 19 % de IVA, 142.800.
    texto = carta(registro(1, precio=100_000), gastos_generales_porcentaje=5, utilidades_porcentaje=15)
    assert "Total neto | $120.000" in texto
    assert "Total con IVA (19 %) | $142.800" in texto


def test_no_revela_datos_internos_ni_afirma_aprobacion_o_envio(caso_demo):  # noqa: F811
    datos, registros = caso_demo
    registros = [*registros, pendiente(99, cantidad=None, motivo="Nos deja poca utilidad y holgura.")]
    texto = texto_de(generar_carta(datos, registros, DatosPlazo(dias_agregados=47, holgura=31, ampliacion=9))).lower()
    for termino in INTERNOS:
        assert termino not in texto, termino
    # Los días internos tampoco salen como número.
    assert not re.search(r"\b(47|31)\b", texto)
    for afirmacion in ("aprobado", "aprobada", "aceptado", "aceptada", "enviad", "g-30"):
        assert afirmacion not in texto, afirmacion


def test_marca_por_completar_lo_que_no_se_sabe():
    def marcados(**datos):
        doc = Document(BytesIO(generar_carta(contrato(**datos), [registro(1)], SIN_PLAZO)))
        return [r.text for p in doc.paragraphs for r in p.runs if r.font.highlight_color == WD_COLOR_INDEX.YELLOW]

    sin_datos = marcados()
    con_datos = marcados(mandante="Municipalidad de Quebrada Clara", proyecto="Centro Cultural")
    assert all(t.startswith("Por completar") for t in sin_datos)
    # Fecha, fecha de la solicitud y firma nunca se saben.
    assert len(con_datos) >= 4
    assert len(sin_datos) > len(con_datos)
    texto = carta(registro(1), mandante="Municipalidad de Quebrada Clara", proyecto="Centro Cultural")
    assert "Municipalidad de Quebrada Clara" in texto and "Centro Cultural" in texto


@pytest.mark.parametrize("dias, esperado", [(None, None), (0, None), (1, "1 día corrido."), (1200, "1.200 días corridos.")])
def test_ampliacion_solo_si_se_pide(dias, esperado):
    texto = carta(registro(1), plazo=DatosPlazo(dias_agregados=77, holgura=7, ampliacion=dias))
    if esperado is None:
        assert "plazo" not in texto.lower()
    else:
        assert esperado in texto


def test_precio_convenido_solo_para_trabajos_aprobados_sin_item():
    partida = Partida(codigo="1.1", descripcion="Ítem", unidad="m2", cantidad=1, precio_unitario=500)
    del_contrato = registro(1, partida="1.1", precio=None)
    assert "convenido" not in carta(del_contrato, partidas=[partida])

    texto = carta(
        del_contrato,
        registro(2, cantidad=1234.125, precio=1_500_000, unidad=None),
        registro(3, decision="pendiente"),
        registro(4, decision="descartada"),
        partidas=[partida],
    )
    assert "Trabajo 2 | Por completar | 1.234,125 | $1.500.000" in texto
    assert not re.search(r"Trabajo [134]\b", texto)


# Aclaraciones


@pytest.mark.parametrize(
    "datos, esperado",
    [
        ({"cantidad": None}, "Trabajo 2: indicar la cantidad requerida."),
        ({"cantidad": 0}, "Trabajo 2: indicar la cantidad requerida."),
        (
            {"cantidad": 40.5, "tipo_cantidad": "ambigua", "partida": "1.1"},
            "Trabajo 2: confirmar si la cantidad de 40,5 m2 es el total requerido o se suma a lo ya contratado.",
        ),
        (
            {"cantidad": 40, "dudas": [Duda(tipo="cantidad", texto="Razonamiento interno.")]},
            "Trabajo 2: confirmar la cantidad y el alcance de este trabajo.",
        ),
    ],
)
def test_pide_aclarar_lo_que_falta_en_la_solicitud(datos, esperado):
    partida = Partida(codigo="1.1", descripcion="Ítem", unidad="m2", cantidad=1, precio_unitario=500)
    texto = carta(registro(1), pendiente(2, **datos), partidas=[partida])
    assert esperado in texto
    assert "interno" not in texto


def test_pide_la_unidad_si_la_solicitud_no_la_indica():
    partida = Partida(codigo="1.1", descripcion="Ítem", unidad="m2", cantidad=1, precio_unitario=500)
    texto = carta(registro(1), pendiente(2, cantidad=3, unidad=None, partida="1.1"), partidas=[partida])
    assert "Trabajo 2: indicar la unidad de medida de la cantidad." in texto


def test_una_duda_de_cantidad_no_acusa_a_la_solicitud_de_poco_clara():
    # El agente también la usa cuando la solicitud pide, con claridad, disminuir o eliminar un trabajo.
    duda = Duda(tipo="cantidad", texto="La solicitud elimina un trabajo contratado.")
    texto = carta(registro(1), pendiente(2, cantidad=40, dudas=[duda]))
    assert "Trabajo 2: confirmar la cantidad y el alcance de este trabajo." in texto


def test_sin_item_no_pregunta_por_lo_ya_contratado():
    texto = carta(registro(1), pendiente(2, cantidad=12, unidad="m2", tipo_cantidad="ambigua"))
    assert "Trabajo 2: confirmar si 12 m2 es la cantidad total requerida." in texto


def test_no_pregunta_por_un_trabajo_sin_respaldo_en_la_solicitud():
    duda = Duda(tipo="cita", texto="Falta una cita de la solicitud que respalde el trabajo.")
    del_contrato = [Cita(documento="contrato", fragmento="Ítem")]
    texto = carta(
        registro(1),
        pendiente(2, cantidad=None, citas=[]),
        pendiente(3, cantidad=None, citas=del_contrato, dudas=[duda]),
        # La solicitud sí lo pide, aunque otra de sus citas haya fallado.
        pendiente(4, cantidad=None, citas=[Cita(documento="peticion", fragmento="Trabajo 4")], dudas=[duda]),
    )
    assert not re.search(r"Trabajo [23]\b", texto)
    assert "Trabajo 4: indicar la cantidad requerida." in texto


def test_pide_la_unidad_tambien_si_el_trabajo_no_tiene_item():
    assert "Trabajo 2: indicar la unidad de medida" in carta(registro(1), pendiente(2, cantidad=3, unidad=None))


def test_una_unidad_desconocida_queda_por_completar():
    datos = generar_carta(contrato(), [registro(1, unidad=None)], SIN_PLAZO)
    celda = Document(BytesIO(datos)).tables[1].rows[1].cells[1]
    assert celda.text == "Por completar"
    assert celda.paragraphs[0].runs[0].font.highlight_color == WD_COLOR_INDEX.YELLOW


def test_no_pide_aclarar_lo_interno_lo_descartado_ni_lo_resuelto():
    resuelto = aplicar_cambio(pendiente(5, cantidad=None), Cambio(cantidad=3), [])
    texto = carta(
        registro(1),
        pendiente(2),  # Solo le falta el precio, que es del contratista.
        pendiente(3, dudas=[Duda(tipo="calce", texto="Calce dudoso.")]),
        registro(4, cantidad=None, precio=None, decision="descartada"),
        resuelto,
    )
    assert "aclarar" not in texto
    assert not re.search(r"Trabajo [2345]\b", texto)


# Formato


def test_los_textos_ajenos_no_rompen_el_documento():
    malo = "a\x00b\x0b\ufffe\n<w:p/> & ]]>\ud800c"
    datos = generar_carta(
        contrato(mandante=malo, proyecto="\x07"),
        [registro(1, descripcion=malo, unidad="m\x012"), pendiente(2, cantidad=None, descripcion=malo)],
        SIN_PLAZO,
    )
    texto = texto_de(datos)
    assert texto.count("a b <w:p/> & ]]> c") == 3
    with ZipFile(BytesIO(datos)) as archivo:
        assert archivo.testzip() is None
        for nombre in archivo.namelist():
            if nombre.endswith((".xml", ".rels")):
                etree.fromstring(archivo.read(nombre))


def test_los_metadatos_no_delatan_la_herramienta():
    propiedades = Document(BytesIO(generar_carta(contrato(), [registro(1)], SIN_PLAZO))).core_properties
    assert (propiedades.author, propiedades.comments) == ("", "")


@pytest.mark.parametrize("registros", [[], [registro(1, decision="pendiente")], [registro(1, precio=None)]])
def test_sin_trabajos_aprobados_explica_que_falta(registros):
    with pytest.raises(SinTrabajosAprobados, match="Aprueba al menos un trabajo.*para descargar la carta"):
        generar_carta(contrato(), registros, SIN_PLAZO)


# Descarga


def guardar(estado="listo", caso=None):
    datos, registros = caso or (None, [])
    persistencia.guardar({
        "id": "a1",
        "estado": estado,
        "error": None,
        "contrato": datos and datos.model_dump(mode="json"),
        "registros": [r.model_dump(mode="json") for r in registros],
    })


def test_descarga_con_los_totales_de_la_pantalla_y_el_ultimo_plazo(cliente, caso_demo):  # noqa: F811
    guardar(caso=caso_demo)
    for dias in (10, 25):
        assert cliente.patch("/analisis/a1/plazo", json={"ampliacion": dias}).status_code == 200
    respuesta = cliente.get("/analisis/a1/carta")
    assert respuesta.status_code == 200
    assert respuesta.headers["content-type"] == TIPO_WORD
    assert respuesta.headers["content-disposition"] == 'attachment; filename="carta-al-mandante.docx"'
    assert respuesta.headers["cache-control"] == "no-store"
    texto = texto_de(respuesta.content)
    pantalla = cliente.get("/analisis/a1").json()
    for clave in ("total_adicionales", "total"):
        assert f"${pantalla[clave]:,}".replace(",", ".") in texto
    assert "25 días corridos" in texto


def test_descargar_un_analisis_inexistente(cliente):  # noqa: F811
    respuesta = cliente.get("/analisis/no-existe/carta")
    assert (respuesta.status_code, respuesta.json()) == (404, {"detail": "Análisis no encontrado."})


@pytest.mark.parametrize("estado, texto", [("procesando", "todavía se está procesando"), ("error", "terminó con un error")])
def test_descargar_un_analisis_que_no_esta_listo(cliente, estado, texto):  # noqa: F811
    guardar(estado)
    respuesta = cliente.get("/analisis/a1/carta")
    assert respuesta.status_code == 409
    assert texto in respuesta.json()["detail"] and "carta" in respuesta.json()["detail"]


def test_descargar_sin_trabajos_aprobados(cliente):  # noqa: F811
    guardar(caso=(contrato(), [registro(1, decision="pendiente")]))
    respuesta = cliente.get("/analisis/a1/carta")
    assert respuesta.status_code == 409
    assert "para descargar la carta" in respuesta.json()["detail"]
