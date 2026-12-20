import math
import unicodedata
from openpyxl import load_workbook
from domain.modelos import Partida


def normalizar(valor):
    texto = str(valor or "").strip().lower()
    return "".join(
        c for c in unicodedata.normalize("NFD", texto)
        if unicodedata.category(c) != "Mn"
    )


def numero_chileno(valor):
    if isinstance(valor, bool) or valor is None:
        raise ValueError("Valor numerico invalido")

    if isinstance(valor, (int, float)):
        resultado = float(valor)
    else:
        texto = str(valor).strip()
        texto = texto.replace("$", "").replace(" ", "")

        resultado = float(
            texto.replace(".", "").replace(",", ".")
        )

    if not math.isfinite(resultado) or resultado < 0:
        raise ValueError("Cantidad o precio invalido")

    return resultado


def leer_contrato(ruta):

    libro = load_workbook(ruta, data_only=True)

    try:
        hoja = libro.active

        requeridas = {
            "item",
            "partida",
            "unidad",
            "cantidad",
            "precio unitario neto"
        }

        encabezado = None
        columnas = {}

        for fila in hoja.iter_rows():
            mapa = {
                normalizar(celda.value): celda.column
                for celda in fila
                if celda.value is not None
            }

            if requeridas.issubset(mapa):
                encabezado = fila[0].row
                columnas = mapa
                break

        if encabezado is None:
            raise ValueError(
                "No se encontraron todas las columnas obligatorias"
            )

        partidas = []
        codigos = set()

        for fila in range(encabezado + 1, hoja.max_row + 1):

            def obtener(nombre):
                return hoja.cell(
                    fila, columnas[nombre]
                ).value

            codigo = obtener("item")
            descripcion = obtener("partida")

            if normalizar(descripcion).startswith("total"):
                continue

            if codigo is None and descripcion is None:
                continue

            if codigo is None or not descripcion:
                raise ValueError(
                    f"Partida incompleta en fila {fila}"
                )

            codigo = str(codigo).strip()

            if codigo in codigos:
                raise ValueError(
                    f"Codigo duplicado: {codigo}"
                )

            unidad = obtener("unidad")

            if not unidad:
                raise ValueError(
                    f"Falta unidad en fila {fila}"
                )

            precio = numero_chileno(
                obtener("precio unitario neto")
            )

            if not precio.is_integer():
                raise ValueError(
                    f"Precio no entero en fila {fila}"
                )

            origen = hoja.cell(
                fila, columnas["partida"]
            ).coordinate

            partida = Partida(
                codigo=codigo,
                descripcion=str(descripcion).strip(),
                unidad=str(unidad).strip(),
                cantidad=numero_chileno(
                    obtener("cantidad")
                ),
                precio_unitario=int(precio),
                celda_origen=f"{hoja.title}!{origen}"
            )

            partidas.append(partida)
            codigos.add(codigo)

        if not partidas:
            raise ValueError(
                "El contrato no contiene partidas"
            )

        return partidas

    finally:
        libro.close()
