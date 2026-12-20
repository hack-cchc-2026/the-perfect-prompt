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

from app.persistencia import guardar, cargar

from app.analizar import procesar

from app.respuesta import armar_respuesta

router = APIRouter()


@router.post(
    "/analisis",
    response_model=AnalisisCreado,
    status_code=202
)
async def crear_analisis(
    background_tasks: BackgroundTasks,
    contrato: UploadFile = File(...),
    peticion: str | None = Form(None),
    peticion_archivo: UploadFile | None = File(None),
    especificaciones: UploadFile | None = File(None),
    bases: UploadFile | None = File(None)
):

    extension = Path(
        contrato.filename or ""
    ).suffix.lower()

    if extension != ".xlsx":

        raise HTTPException(
            status_code=400,
            detail=(
                "El presupuesto del contrato debe estar en Excel (.xlsx). "
                "Si lo tienes en PDF, copia las partidas a una planilla"
            )
        )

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

    for archivo in (
        peticion_archivo,
        especificaciones,
        bases
    ):

        if archivo is not None:

            extension = Path(
                archivo.filename or ""
            ).suffix.lower()

            if extension != ".pdf":

                raise HTTPException(
                    status_code=400,
                    detail="La solicitud, las especificaciones y las bases deben estar en PDF."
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

    guardar({
        "id": identificador,
        "estado": "procesando",
        "error": None,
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
