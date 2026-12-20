from uuid import uuid4
from pathlib import Path
from tempfile import mkdtemp

from fastapi import (
    APIRouter,
    BackgroundTasks,
    File,
    Form,
    HTTPException,
    UploadFile
)

from app.esquemas import (
    AnalisisCreado,
    AnalisisRespuesta
)

from app.carga import exigir_excel, exigir_pdf

from app.errores import MENSAJES

from app.persistencia import guardar, cargar, cargar_documentos

from app.analizar import procesar

from app.respuesta import armar_respuesta

router = APIRouter()

LARGO_TITULO = 80


def titular(peticion: str | None, archivo: str | None) -> str | None:
    """Nombre corto de la solicitud para el historial: el asunto, la primera línea o el nombre del PDF."""

    if peticion and peticion.strip():

        lineas = [linea.strip() for linea in peticion.splitlines() if linea.strip()]

        titulo = next(
            (l.split(":", 1)[1].strip() for l in lineas if l.lower().startswith("asunto:") and l.split(":", 1)[1].strip()),
            lineas[0]
        )

        return titulo if len(titulo) <= LARGO_TITULO else titulo[:LARGO_TITULO - 1] + "…"

    return Path(archivo).stem if archivo else None

# Nombres que espera `procesar`.
NOMBRES = {
    "contrato": "contrato.xlsx",
    "especificaciones": "especificaciones.pdf",
    "bases": "bases.pdf"
}


@router.post(
    "/analisis",
    response_model=AnalisisCreado,
    status_code=202
)
async def crear_analisis(
    background_tasks: BackgroundTasks,
    contrato: UploadFile | None = File(None),
    obra_id: str | None = Form(None),
    peticion: str | None = Form(None),
    peticion_archivo: UploadFile | None = File(None),
    especificaciones: UploadFile | None = File(None),
    bases: UploadFile | None = File(None)
):

    if obra_id:

        if contrato or especificaciones or bases:

            raise HTTPException(
                status_code=400,
                detail="Con una obra guardada solo se carga la solicitud."
            )

    elif contrato is None:

        raise HTTPException(
            status_code=422,
            detail=MENSAJES["contrato"]
        )

    else:

        exigir_excel(contrato)

    tiene_texto = bool(
        peticion and peticion.strip()
    )

    tiene_pdf = peticion_archivo is not None

    if tiene_texto == tiene_pdf:

        raise HTTPException(
            status_code=400,
            detail=(
                "Debes ingresar una solicitud como texto "
                "o como PDF, pero no ambas."
            )
        )

    exigir_pdf(peticion_archivo, especificaciones, bases)

    documentos_obra = cargar_documentos(obra_id) if obra_id else {}

    if documentos_obra is None:

        raise HTTPException(
            status_code=404,
            detail="La obra no existe. Vuelve a cargar sus documentos."
        )

    identificador = str(uuid4())

    # Se leen después de responder, cuando la carga ya se cerró.

    carpeta = Path(mkdtemp(prefix="analisis-"))

    for nombre, archivo in (
        ("contrato.xlsx", contrato),
        ("peticion.pdf", peticion_archivo),
        ("especificaciones.pdf", especificaciones),
        ("bases.pdf", bases)
    ):

        if archivo is not None:

            (carpeta / nombre).write_bytes(await archivo.read())

    for tipo, contenido in documentos_obra.items():

        (carpeta / NOMBRES[tipo]).write_bytes(contenido)

    guardar({
        "id": identificador,
        "estado": "procesando",
        "error": None,
        "obra_id": obra_id,
        "titulo": titular(peticion, peticion_archivo.filename if peticion_archivo else None),
        "contrato": None,
        "registros": []
    })

    background_tasks.add_task(
        procesar,
        identificador,
        carpeta,
        peticion
    )

    return AnalisisCreado(
        id=identificador
    )


@router.get(
    "/analisis/{identificador}",
    response_model=AnalisisRespuesta
)
def consultar_analisis(identificador: str):

    datos = cargar(identificador)

    if datos is None:

        raise HTTPException(
            status_code=404,
            detail="Análisis no encontrado."
        )

    return armar_respuesta(datos)
