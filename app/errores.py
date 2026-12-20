"""Errores 422 como un solo texto en español: la pantalla muestra `detail` tal cual."""

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

MENSAJES = {
    "contrato": "Falta el presupuesto del contrato en Excel (.xlsx).",
    "peticion": "La solicitud debe ser un texto.",
    "peticion_archivo": "La solicitud debe ser un archivo PDF.",
    "especificaciones": "Las especificaciones deben ser un archivo PDF.",
    "bases": "Las bases deben ser un archivo PDF.",
    "obra_id": "La obra no es válida.",
    "decision": "La decisión debe ser pendiente, aprobada o descartada.",
    "partida": "La partida debe ser el código de un ítem del presupuesto del contrato.",
    "cantidad": "La cantidad debe ser un número.",
    "dias_agregados": "Los días agregados deben ser un entero igual o mayor que cero.",
    "holgura": "La holgura debe ser un entero igual o mayor que cero.",
    "ampliacion": "La ampliación debe ser un entero igual o mayor que cero.",
    "precio_unitario": "El precio debe ser un número entero de pesos.",
    "query": "La búsqueda debe describir un producto (2 a 200 caracteres).",
    "subcontratado": "Indica si el trabajo es propio o subcontratado.",
    "estado": "El estado del presupuesto debe ser pendiente, aprobado o rechazado.",
    "documento_numero": "El número del documento debe ser un texto.",
    "documento_fecha": "La fecha del documento no es válida.",
}


async def datos_invalidos(_: Request, error: RequestValidationError) -> JSONResponse:
    # `loc` es ("body", campo, ...); sin un campo conocido, el cuerpo completo está mal.
    campos = [e["loc"][1] if len(e["loc"]) > 1 else None for e in error.errors()]
    mensajes = [MENSAJES.get(c, "Los datos enviados no son válidos.") for c in campos]
    return JSONResponse({"detail": " ".join(dict.fromkeys(mensajes))}, status_code=422)
