"""Análisis real: lee los documentos, llama al agente y guarda el resultado."""

import logging
import os
import shutil
from pathlib import Path

from agent.extractor import AgenteExtractor
from agent.gemini_provider import GeminiProvider
from agent.grabado import ProveedorGrabado
from agent.provider import ErrorProveedor
from app.persistencia import guardar
from domain.reglas import Registro
from domain.recomendacion import DatosPlazo, parametros_multa_del_caso
from ingest.excel_reader import leer_presupuesto
from ingest.pdf_reader import leer_pdf

registro_errores = logging.getLogger(__name__)


def crear_proveedor():
    """El respaldo se activa solo por configuración: una falla de Gemini nunca lo activa."""
    if os.getenv("RESPUESTA_GRABADA", "").strip() == "1":
        return ProveedorGrabado()
    return GeminiProvider()


def limpiar_texto(texto: str) -> str:
    """El navegador manda los saltos de línea como CRLF; así el prompt no depende de eso."""
    return "\n".join(texto.strip().splitlines())


def procesar(identificador: str, carpeta: Path, peticion: str | None) -> None:
    """`carpeta` trae `contrato.xlsx` y, si se cargaron, `peticion.pdf` y `especificaciones.pdf`. Se borra al final."""
    datos = {
        "id": identificador,
        "estado": "error",
        "error": None,
        "contrato": None,
        "registros": [],
        "grabada": False,
        "plazo": DatosPlazo().model_dump(mode="json"),
        "reglas_multa": parametros_multa_del_caso().model_dump(mode="json"),
    }
    try:
        contrato = leer_presupuesto(carpeta / "contrato.xlsx")
        texto = limpiar_texto(peticion or "") or _leer("La solicitud", carpeta / "peticion.pdf")
        ruta_especificaciones = carpeta / "especificaciones.pdf"
        especificaciones = (
            _leer("Las especificaciones", ruta_especificaciones) if ruta_especificaciones.exists() else None
        )
        proveedor = crear_proveedor()
        datos["grabada"] = isinstance(proveedor, ProveedorGrabado)
        trabajos = AgenteExtractor(proveedor).extraer(contrato.partidas, texto, especificaciones)
        datos |= {
            "estado": "listo",
            "contrato": contrato.model_dump(mode="json"),
            "registros": [Registro(extraido=t).model_dump(mode="json") for t in trabajos],
        }
    except (ValueError, ErrorProveedor) as error:
        datos["error"] = _cerrar(str(error))
    except Exception:
        registro_errores.exception("Falló el análisis %s", identificador)
        datos["error"] = "No se pudo completar el análisis. Vuelve a intentar."
    finally:
        shutil.rmtree(carpeta, ignore_errors=True)
    guardar(datos)


def _leer(documento: str, ruta: Path) -> list[str]:
    try:
        return leer_pdf(ruta)
    except ValueError as error:
        raise ValueError(f"{documento}: {error}") from error


def _cerrar(mensaje: str) -> str:
    return mensaje if mensaje.endswith(".") else f"{mensaje}."
