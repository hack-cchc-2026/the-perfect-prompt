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

from app.demo import crear_contrato_demo

from app.adaptador_demo import (
    crear_registros_demo,
    calcular_trabajo_demo
)

from domain.modelos import ContratoLeido
from domain.reglas import Registro, resumir


router = APIRouter()


def procesar_demo(identificador):

    try:

        contrato = crear_contrato_demo()

        registros = crear_registros_demo()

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
            "error": "No fue posible generar el analisis de ejemplo.",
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
                "Debes ingresar una peticion como texto "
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
                    detail="La peticion y las especificaciones deben estar en PDF."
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
            detail="Analisis no encontrado."
        )

    if datos["estado"] != "listo":

        return AnalisisRespuesta(
            id=identificador,
            estado=datos["estado"],
            error=datos["error"]
        )

    contrato = ContratoLeido.model_validate(
        datos["contrato"]
    )

    registros = [
        Registro.model_validate(r)
        for r in datos["registros"]
    ]

    trabajos = [
        calcular_trabajo_demo(
            registro,
            contrato.partidas
        )
        for registro in registros
    ]

    resumen = resumir(
        registros,
        contrato.partidas,
        contrato.total_neto
    )

    return AnalisisRespuesta(
        id=identificador,
        estado="listo",
        error=None,
        total_contrato=resumen.total_contrato,
        costo_directo=resumen.costo_directo,
        gastos_generales=resumen.gastos_generales,
        utilidades=resumen.utilidades,
        total_adicionales=resumen.total_adicionales,
        iva=resumen.iva,
        total=resumen.total,
        porcentaje=resumen.porcentaje,
        trabajos=trabajos
    )
