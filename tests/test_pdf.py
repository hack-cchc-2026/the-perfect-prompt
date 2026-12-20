from pathlib import Path

import pytest

from pypdf import PdfReader, PdfWriter

from ingest.pdf_reader import leer_pdf


PETICION = "data/sample/peticion-escenario.pdf"
ESPECIFICACIONES = "data/sample/especificaciones-centro-cultural.pdf"


def sin_espacios(texto):
    return "".join(texto.split())


def test_peticion_trae_los_trabajos_y_sus_cantidades():
    texto = " ".join(" ".join(leer_pdf(PETICION)).split())

    for fragmento in [
        "142 m2", "28 m2", "9,3 m3", "380 kg", "36 m2", "26 m2",
        "19 m2", "11,2 ml", "12 m2", "proyectores LED",
        "hormigón G-25", "policarbonato", "doble pasamanos",
        "obras extraordinarias",
    ]:
        assert fragmento in texto


def test_peticion_en_pdf_y_en_texto_coinciden():
    texto = Path("data/sample/peticion-escenario.txt").read_text("utf-8")

    assert sin_espacios("".join(leer_pdf(PETICION))) == sin_espacios(texto)


def test_especificaciones_ubican_la_pintura_en_su_pagina():
    paginas = leer_pdf(ESPECIFICACIONES)

    con_pintura = [
        numero for numero, texto in enumerate(paginas, start=1)
        if "Chilcorrofin" in texto and "granos de cuarzo" in texto
    ]

    assert con_pintura == [3]
    assert not any("doble pasamanos" in texto for texto in paginas)


def test_conserva_las_paginas_vacias(tmp_path):
    ruta = tmp_path / "con_vacia.pdf"
    escritor = PdfWriter()
    escritor.add_blank_page(width=600, height=800)
    escritor.add_page(PdfReader(PETICION).pages[0])
    escritor.write(ruta)

    paginas = leer_pdf(ruta)

    assert len(paginas) == 2
    assert paginas[0].strip() == ""
    assert "escenario" in paginas[1]


def test_pdf_sin_texto(tmp_path):
    ruta = tmp_path / "escaneado.pdf"
    escritor = PdfWriter()
    escritor.add_blank_page(width=600, height=800)
    escritor.write(ruta)

    with pytest.raises(ValueError, match="no tiene texto"):
        leer_pdf(ruta)


def test_pdf_cifrado(tmp_path):
    ruta = tmp_path / "cifrado.pdf"
    escritor = PdfWriter(clone_from=PETICION)
    escritor.encrypt("secreto", algorithm="RC4-128")
    escritor.write(ruta)

    with pytest.raises(ValueError, match="contraseña"):
        leer_pdf(ruta)


@pytest.mark.parametrize("contenido", [
    b"",
    b"esto no es un PDF",
    b"%PDF-1.7\nbasura",
    b"%PDF-1.7\n%%EOF",
])
def test_pdf_danado_o_que_no_es_pdf(tmp_path, contenido):
    ruta = tmp_path / "malo.pdf"
    ruta.write_bytes(contenido)

    with pytest.raises(ValueError, match="dañado o no es un PDF"):
        leer_pdf(ruta)


def test_pdf_truncado(tmp_path):
    ruta = tmp_path / "truncado.pdf"
    original = Path(ESPECIFICACIONES).read_bytes()
    ruta.write_bytes(original[:len(original) // 2])

    with pytest.raises(ValueError):
        leer_pdf(ruta)
