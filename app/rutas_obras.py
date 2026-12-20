"""Obras guardadas: sus documentos se cargan una vez y sirven para varias solicitudes."""

from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.analizar import cerrar, leer_documento
from app.carga import exigir_excel, exigir_pdf
from app.esquemas import Obra
from app.persistencia import guardar_obra, listar_obras
from ingest.excel_reader import leer_presupuesto

router = APIRouter()


@router.post("/obras", response_model=Obra, status_code=201)
def crear_obra(
    contrato: UploadFile = File(...),
    especificaciones: UploadFile | None = File(None),
    bases: UploadFile | None = File(None),
):
    """Lee los documentos antes de guardarlos: una obra guardada siempre se puede analizar."""
    exigir_excel(contrato)
    exigir_pdf(especificaciones, bases)
    cargados = {"contrato": contrato, "especificaciones": especificaciones, "bases": bases}
    archivos = [(tipo, a.filename, a.file.read()) for tipo, a in cargados.items() if a is not None]
    contenidos = {tipo: contenido for tipo, _, contenido in archivos}

    with TemporaryDirectory(prefix="obra-") as carpeta:
        try:
            ruta = Path(carpeta) / "contrato.xlsx"
            ruta.write_bytes(contenidos["contrato"])
            leido = leer_presupuesto(ruta)
            for tipo, documento in (("especificaciones", "Las especificaciones"), ("bases", "Las bases")):
                if tipo in contenidos:
                    ruta = Path(carpeta) / f"{tipo}.pdf"
                    ruta.write_bytes(contenidos[tipo])
                    leer_documento(documento, ruta)
        except ValueError as error:
            raise HTTPException(status_code=400, detail=cerrar(str(error))) from error

    return guardar_obra((leido.proyecto or "").strip() or Path(contrato.filename).stem, archivos)


@router.get("/obras", response_model=list[Obra])
def consultar_obras():
    return listar_obras()
