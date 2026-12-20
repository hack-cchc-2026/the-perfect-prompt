from pypdf import PdfReader
from pypdf.errors import DependencyError, FileNotDecryptedError


def leer_pdf(ruta) -> list[str]:
    """Devuelve el texto de cada página; el índice 0 es la página 1.

    Las páginas sin texto quedan como cadena vacía, para que la numeración
    siga calzando con la del documento.
    """

    try:
        with open(ruta, "rb") as archivo:
            paginas = [
                pagina.extract_text() or ""
                for pagina in PdfReader(archivo).pages
            ]

    except (FileNotFoundError, PermissionError):
        raise

    except (FileNotDecryptedError, DependencyError) as error:
        raise ValueError(
            "El PDF está protegido con contraseña. "
            "Guárdalo sin protección y vuelve a cargarlo"
        ) from error

    # pypdf no unifica los errores de un archivo dañado.
    except Exception as error:
        raise ValueError(
            "No se pudo leer el PDF: el archivo está dañado o no es un PDF"
        ) from error

    if not paginas:
        raise ValueError(
            "No se pudo leer el PDF: el archivo está dañado o no es un PDF"
        )

    if not any(texto.strip() for texto in paginas):
        raise ValueError(
            "El PDF no tiene texto: parece escaneado. "
            "Carga una versión con texto seleccionable"
        )

    return paginas
