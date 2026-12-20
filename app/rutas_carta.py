from fastapi import APIRouter, HTTPException, Response

from app.persistencia import cargar
from app.respuesta import leer_registros
from domain.recomendacion import DatosPlazo
from output.anexo import SinTrabajosAprobados
from output.carta import generar_carta

TIPO_WORD = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
NO_LISTO = {
    "procesando": "El análisis todavía se está procesando. Espera a que termine para descargar la carta.",
    "error": "El análisis terminó con un error, así que no hay una carta para descargar.",
}

router = APIRouter()


@router.get("/analisis/{identificador}/carta", response_class=Response)
def descargar_carta(identificador: str):
    datos = cargar(identificador)
    if datos is None:
        raise HTTPException(404, "Análisis no encontrado.")
    if datos["estado"] != "listo":
        raise HTTPException(409, NO_LISTO.get(datos["estado"], "El análisis no está listo."))
    plazo = DatosPlazo.model_validate(datos.get("plazo") or {})
    try:
        contenido = generar_carta(*leer_registros(datos), plazo)
    except SinTrabajosAprobados as error:
        raise HTTPException(409, str(error)) from error
    return Response(
        contenido,
        media_type=TIPO_WORD,
        headers={
            "Content-Disposition": 'attachment; filename="carta-al-mandante.docx"',
            # La carta cambia con cada corrección: no se debe servir una copia anterior.
            "Cache-Control": "no-store",
        },
    )
