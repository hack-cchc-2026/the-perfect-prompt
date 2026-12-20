"""Formatos admitidos de los documentos que se cargan."""

from pathlib import Path

from fastapi import HTTPException, UploadFile


def _extension(archivo: UploadFile) -> str:
    return Path(archivo.filename or "").suffix.lower()


def exigir_excel(contrato: UploadFile) -> None:
    if _extension(contrato) != ".xlsx":
        raise HTTPException(
            status_code=400,
            detail="El presupuesto del contrato debe estar en Excel (.xlsx). "
            "Si lo tienes en PDF, copia las partidas a una planilla",
        )


def exigir_pdf(*archivos: UploadFile | None) -> None:
    if any(a is not None and _extension(a) != ".pdf" for a in archivos):
        raise HTTPException(
            status_code=400,
            detail="La solicitud, las especificaciones y las bases deben estar en PDF.",
        )
