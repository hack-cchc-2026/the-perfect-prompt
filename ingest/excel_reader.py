import math
import unicodedata

from pathlib import Path
from openpyxl import load_workbook

from domain.modelos import Partida, ContratoLeido


def normalizar(valor):

    texto = str(valor or "").strip().lower()

    texto = "".join(
        c for c in unicodedata.normalize("NFD", texto)
        if unicodedata.category(c) != "Mn"
    )

    return " ".join(texto.split())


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


def entero_chileno(valor):

    numero = numero_chileno(valor)

    if not numero.is_integer():
        raise ValueError("El monto debe estar expresado en pesos enteros")

    return int(numero)


def leer_encabezado(hoja, fila_encabezado):

    datos = {
        "mandante": None,
        "proyecto": None,
        "direccion": None
    }

    for fila in hoja.iter_rows(
        min_row=1,
        max_row=fila_encabezado - 1
    ):

        for indice, celda in enumerate(fila):

            etiqueta = normalizar(
                celda.value
            ).rstrip(":")

            if etiqueta not in datos:
                continue

            for siguiente in fila[indice + 1:]:

                if siguiente.value is not None:

                    texto = str(
                        siguiente.value
                    ).strip()

                    datos[etiqueta] = texto or None

                    break

    return datos


def leer_presupuesto(ruta):

    ruta = Path(ruta)

    if ruta.suffix.lower() != ".xlsx":

        raise ValueError(
            "El presupuesto del contrato debe estar en Excel (.xlsx). "
            "Si lo tienes en PDF, copia las partidas a una planilla"
        )

    libro = load_workbook(
        ruta,
        data_only=True
    )

    try:

        hoja = libro.active

        requeridas = {
            "item",
            "partida",
            "unidad",
            "cantidad",
            "precio unitario neto",
            "total neto"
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

        datos = leer_encabezado(
            hoja,
            encabezado
        )

        partidas = []
        codigos = set()
        total_neto = None

        for fila in range(
            encabezado + 1,
            hoja.max_row + 1
        ):

            def obtener(nombre):

                return hoja.cell(
                    fila,
                    columnas[nombre]
                ).value

            codigo = obtener("item")
            descripcion = obtener("partida")
            unidad = obtener("unidad")
            cantidad = obtener("cantidad")
            precio = obtener("precio unitario neto")
            total_fila = obtener("total neto")

            valores_fila = [
                celda.value
                for celda in hoja[fila]
            ]

            textos = [
                normalizar(valor).rstrip(":")
                for valor in valores_fila
            ]

            # Leer el total declarado en el presupuesto.

            if "total neto" in textos:

                if total_fila is None:

                    raise ValueError(
                        "La fila TOTAL NETO no contiene un monto"
                    )

                if total_neto is not None:

                    raise ValueError(
                        "Existe mas de una fila TOTAL NETO"
                    )

                total_neto = entero_chileno(total_fila)

                continue

            # Ignorar partidas incluidas en gastos generales.

            if any(
                "incluido en gastos generales" in texto
                for texto in textos
            ):

                continue

            # Ignorar filas completamente vacias.

            if all(
                valor is None
                for valor in valores_fila
            ):

                continue

            # Ignorar titulos de capitulos sin datos economicos.

            if (
                descripcion
                and unidad is None
                and cantidad is None
                and precio is None
                and total_fila is None
            ):

                continue

            # Ignorar subtotales y recargos del presupuesto.

            if (
                codigo is None
                and unidad is None
                and cantidad is None
                and precio is None
                and total_fila is not None
            ):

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

            if not unidad:

                raise ValueError(
                    f"Falta unidad en fila {fila}"
                )

            if cantidad is None or precio is None:

                raise ValueError(
                    f"Falta cantidad o precio en fila {fila}"
                )

            origen = hoja.cell(
                fila,
                columnas["partida"]
            ).coordinate

            partida = Partida(

                codigo=codigo,

                descripcion=str(
                    descripcion
                ).strip(),

                unidad=str(
                    unidad
                ).strip(),

                cantidad=numero_chileno(
                    cantidad
                ),

                precio_unitario=entero_chileno(
                    precio
                ),

                celda_origen=(
                    f"{hoja.title}!{origen}"
                )

            )

            partidas.append(partida)
            codigos.add(codigo)

        if not partidas:

            raise ValueError(
                "El contrato no contiene partidas"
            )

        if total_neto is None:

            raise ValueError(
                "No se encontro la fila TOTAL NETO"
            )

        return ContratoLeido(

            partidas=partidas,

            total_neto=total_neto,

            mandante=datos["mandante"],

            proyecto=datos["proyecto"],

            direccion=datos["direccion"]

        )

    finally:

        libro.close()


def leer_contrato(ruta):

    return leer_presupuesto(ruta).partidas
