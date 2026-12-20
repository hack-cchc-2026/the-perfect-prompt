"""Obras guardadas: sus documentos se cargan una vez y sirven para varias solicitudes."""

from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.analizar import cerrar, leer_documento
from app.carga import exigir_excel, exigir_pdf
from app.esquemas import Obra, ResumenSolicitud
from app.persistencia import existe_obra, guardar_obra, listar_analisis, listar_obras, reemplazar_documento
from app.respuesta import armar_respuesta
from ingest.excel_reader import leer_presupuesto

router = APIRouter()


TIPOS = ("contrato", "especificaciones", "bases")
ETIQUETAS_PDF = {"especificaciones": "Las especificaciones", "bases": "Las bases"}


def validar_documentos(contenidos: dict[str, bytes]):
    """Lee cada documento; si alguno no se puede leer, 400. Devuelve el presupuesto leído, si vino."""
    leido = None
    with TemporaryDirectory(prefix="obra-") as carpeta:
        try:
            for tipo, contenido in contenidos.items():
                ruta = Path(carpeta) / (f"{tipo}.xlsx" if tipo == "contrato" else f"{tipo}.pdf")
                ruta.write_bytes(contenido)
                if tipo == "contrato":
                    leido = leer_presupuesto(ruta)
                else:
                    leer_documento(ETIQUETAS_PDF[tipo], ruta)
        except ValueError as error:
            raise HTTPException(status_code=400, detail=cerrar(str(error))) from error
    return leido


def validar_documento(tipo: str, contenido: bytes):
    return validar_documentos({tipo: contenido})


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

    leido = validar_documentos(contenidos)

    return guardar_obra((leido.proyecto or "").strip() or Path(contrato.filename).stem, archivos)


@router.get("/obras", response_model=list[Obra])
def consultar_obras():
    return listar_obras()


@router.put("/obras/{obra_id}/documentos/{tipo}", response_model=Obra)
def reemplazar_documento_de_obra(obra_id: str, tipo: str, archivo: UploadFile = File(...)):
    """Cambia un documento (o carga uno que faltaba). No toca el nombre de la obra ni las solicitudes ya analizadas."""
    if tipo not in TIPOS:
        raise HTTPException(status_code=404, detail="Ese documento no existe.")
    if tipo == "contrato":
        exigir_excel(archivo)
    else:
        exigir_pdf(archivo)
    validar_documento(tipo, contenido := archivo.file.read())
    obra = reemplazar_documento(obra_id, tipo, archivo.filename, contenido)
    if obra is None:
        raise HTTPException(status_code=404, detail="La obra no existe.")
    return obra


@router.get("/obras/{obra_id}/analisis", response_model=list[ResumenSolicitud])
def consultar_solicitudes_de_obra(obra_id: str):
    """Historial de la obra, la última solicitud primero."""
    if not existe_obra(obra_id):
        raise HTTPException(status_code=404, detail="La obra no existe.")
    resumenes = []
    for datos, creado_en in listar_analisis(obra_id):
        resumen = ResumenSolicitud(id=datos["id"], titulo=datos.get("titulo"), creado_en=creado_en, estado=datos["estado"])
        if datos["estado"] == "listo":
            a = armar_respuesta(datos)
            resumen = resumen.model_copy(update={
                "anexo_estado": a.anexo.estado if a.anexo else "pendiente",
                "trabajos": len(a.trabajos),
                "total_adicionales": a.total_adicionales,
                "porcentaje": a.porcentaje,
                "recomendacion": a.recomendacion.estado if a.recomendacion else None,
            })
        resumenes.append(resumen)
    return resumenes
