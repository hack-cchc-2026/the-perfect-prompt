from fastapi import APIRouter, HTTPException, Response

from app.persistencia import cargar
from app.respuesta import leer_registros, leer_topes
from output.anexo import SinTrabajosAprobados, generar_anexo

TIPO_EXCEL = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
NO_LISTO = {
    "procesando": "El análisis todavía se está procesando. Espera a que termine para descargar el presupuesto.",
    "error": "El análisis terminó con un error, así que no hay un presupuesto para descargar.",
}

router = APIRouter()


@router.get("/analisis/{identificador}/solicitud", response_class=Response)
def descargar_solicitud(identificador: str):
    datos = cargar(identificador)
    if datos is None:
        raise HTTPException(404, "Análisis no encontrado.")
    if datos["estado"] != "listo":
        raise HTTPException(409, NO_LISTO.get(datos["estado"], "El análisis no está listo."))
    try:
        contenido = generar_anexo(*leer_registros(datos), *leer_topes(datos))
    except SinTrabajosAprobados as error:
        raise HTTPException(409, str(error)) from error
    return Response(
        contenido,
        media_type=TIPO_EXCEL,
        headers={
            "Content-Disposition": 'attachment; filename="presupuesto.xlsx"',
            # El anexo cambia con cada corrección: no se debe servir una copia anterior.
            "Cache-Control": "no-store",
        },
    )
