from uuid import uuid4
from pathlib import Path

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

from app.demo import crear_contrato_demo, crear_trabajos_demo

from app.respuesta import armar_respuesta

from domain.reglas import Registro


router = APIRouter()


def procesar_demo(identificador):

    try:

        contrato = crear_contrato_demo()

        registros = [
            Registro(extraido=trabajo)
            for trabajo in crear_trabajos_demo()
        ]

        guardar({
            "id": identificador,
            "estado": "listo",
            "error": None,
            "contrato": contrato.model_dump(mode="json"),
            "registros": [
                r.model_dump(mode="json")
                for r in registros
            ]
        })

    except Exception:

        guardar({
            "id": identificador,
            "estado": "error",
            "error": "No fue posible generar el análisis de ejemplo.",
            "contrato": None,
            "registros": []
        })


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
    especificaciones: UploadFile | None = File(None)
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
                "Debes ingresar una petición como texto "
                "o como PDF, pero no ambas."
            )
        )

    for archivo in (
        peticion_archivo,
        especificaciones
    ):

        if archivo is not None:

            extension = Path(
                archivo.filename or ""
            ).suffix.lower()

            if extension != ".pdf":

                raise HTTPException(
                    status_code=400,
                    detail="La petición y las especificaciones deben estar en PDF."
                )

    identificador = str(uuid4())

    guardar({
        "id": identificador,
        "estado": "procesando",
        "error": None,
        "contrato": None,
        "registros": []
    })

    background_tasks.add_task(
        procesar_demo,
        identificador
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
