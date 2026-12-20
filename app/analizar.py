"""Análisis real: lee los documentos, llama al agente y guarda el resultado."""

import logging
import os
import shutil
from pathlib import Path

from agent.bases import leer_reglas
from agent.extractor import AgenteExtractor
from agent.gemini_provider import GeminiProvider
from agent.grabado import ProveedorGrabado
from agent.provider import ErrorProveedor
from app.cotizacion import cotizar_partidas_nuevas
from app.persistencia import cargar, guardar
from domain.reglas import Registro
from domain.recomendacion import DatosPlazo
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
    """`carpeta` trae `contrato.xlsx` y, si se cargaron, `peticion.pdf`, `especificaciones.pdf` y `bases.pdf`.

    Se borra al final.
    """
    previo = cargar(identificador) or {}
    datos = {
        "id": identificador,
        "obra_id": previo.get("obra_id"),
        "titulo": previo.get("titulo"),
        "estado": "error",
        "error": None,
        "contrato": None,
        "registros": [],
        "grabada": False,
        "plazo": DatosPlazo().model_dump(mode="json"),
        "bases": None,
    }
    try:
        contrato = leer_presupuesto(carpeta / "contrato.xlsx")
        texto = limpiar_texto(peticion or "") or leer_documento("La solicitud", carpeta / "peticion.pdf")
        ruta_especificaciones = carpeta / "especificaciones.pdf"
        especificaciones = (
            leer_documento("Las especificaciones", ruta_especificaciones) if ruta_especificaciones.exists() else None
        )
        ruta_bases = carpeta / "bases.pdf"
        paginas_bases = leer_documento("Las bases", ruta_bases) if ruta_bases.exists() else None
        proveedor = crear_proveedor()
        datos["grabada"] = isinstance(proveedor, ProveedorGrabado)
        trabajos = AgenteExtractor(proveedor).extraer(contrato.partidas, texto, especificaciones)
        # Si falla la lectura de las bases, los trabajos igual sirven.
        bases = leer_reglas(proveedor, paginas_bases) if paginas_bases else None
        registros = [Registro(extraido=t) for t in trabajos]
        cotizaciones = {}
        if not datos["grabada"]:
            registros, cotizaciones = cotizar_partidas_nuevas(
                registros, contrato.partidas
            )
        datos |= {
            "cotizaciones": cotizaciones,
            "estado": "listo",
            "bases": bases.model_dump(mode="json") if bases else None,
            "contrato": contrato.model_dump(mode="json"),
            "registros": [r.model_dump(mode="json") for r in registros],
        }
    except (ValueError, ErrorProveedor) as error:
        datos["error"] = cerrar(str(error))
    except Exception:
        registro_errores.exception("Falló el análisis %s", identificador)
        datos["error"] = "No se pudo completar el análisis. Vuelve a intentar."
    finally:
        shutil.rmtree(carpeta, ignore_errors=True)
    guardar(datos)


def leer_documento(documento: str, ruta: Path) -> list[str]:
    try:
        return leer_pdf(ruta)
    except ValueError as error:
        raise ValueError(f"{documento}: {error}") from error


def cerrar(mensaje: str) -> str:
    return mensaje if mensaje.endswith(".") else f"{mensaje}."
