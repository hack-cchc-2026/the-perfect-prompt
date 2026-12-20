import math
import re
import unicodedata
from decimal import Decimal, InvalidOperation

from pathlib import Path
from openpyxl import load_workbook

from domain.modelos import Partida, ContratoLeido


# Titulos aceptados para cada columna, en orden de preferencia.

COLUMNAS = {
    "item": ("item",),
    "partida": ("partida", "descripcion"),
    "unidad": ("unidad", "unid"),
    "cantidad": ("cantidad", "cant"),
    "precio unitario": (
        "precio unitario neto",
        "precio unitario",
        "p. unitario"
    ),
    "total": ("total neto", "total")
}

# "Inc precio puerta", "Inc item 3.6.1.1", "Incluido precio WC".

INCLUIDO = re.compile(r"(inc|incl|incluid[oa]s?)\b")

INCLUIDO_EN_GASTOS = re.compile(
    r"incluid[oa]s? en gastos? generales"
)

PORCENTAJE = re.compile(r"(?<![\d.,])([+-]?\d+(?:[.,]\d+)?)\s*%")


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
        texto = "".join(str(valor).split()).replace("$", "")

        # El punto separa miles solo si deja grupos de tres digitos.

        if re.fullmatch(r"[1-9]\d{0,2}(\.\d{3})+(,\d+)?", texto):
            texto = texto.replace(".", "").replace(",", ".")

        elif re.fullmatch(r"\d+([.,]\d+)?", texto):
            texto = texto.replace(",", ".")

        else:
            raise ValueError(f"Valor numerico invalido: {valor!r}")

        resultado = float(texto)

    if not math.isfinite(resultado) or resultado < 0:
        raise ValueError("Cantidad o precio invalido")

    return resultado


def entero_chileno(valor):

    numero = numero_chileno(valor)

    # Las formulas de Excel dejan ruido, como 14515799.999999998.

    if abs(numero - round(numero)) > 0.001:
        raise ValueError("El monto debe estar expresado en pesos enteros")

    return round(numero)


def abrir_libro(ruta):

    try:
        return load_workbook(ruta, data_only=True)

    except (FileNotFoundError, PermissionError):
        raise

    # openpyxl no unifica los errores de un archivo dañado.

    except Exception as error:

        raise ValueError(
            "No se pudo leer el presupuesto del contrato: el archivo está dañado "
            "o no es un Excel (.xlsx) válido"
        ) from error


def buscar_columnas(fila):

    """Devuelve las columnas reconocidas en una fila de titulos."""

    titulos = {}

    for celda in fila:
        titulos.setdefault(
            normalizar(celda.value).rstrip(".:"),
            celda.column
        )

    return {
        columna: next(
            titulos[nombre] for nombre in nombres if nombre in titulos
        )
        for columna, nombres in COLUMNAS.items()
        if any(nombre in titulos for nombre in nombres)
    }


def buscar_encabezado(hoja):

    mejor = {}

    for fila in hoja.iter_rows():

        columnas = buscar_columnas(fila)

        if len(columnas) == len(COLUMNAS):
            return fila[0].row, columnas

        if len(columnas) > len(mejor):
            mejor = columnas

    faltan = [nombre for nombre in COLUMNAS if nombre not in mejor]

    raise ValueError(
        "No se encontraron todas las columnas obligatorias. "
        f"Falta: {', '.join(faltan)}"
    )


def leer_numero(convertir, valor, nombre, fila):

    try:
        return convertir(valor)

    except ValueError as error:

        raise ValueError(
            f"{nombre} no válido en fila {fila}: {error}"
        ) from error


def leer_porcentaje(textos, nombre, fila):
    texto = " ".join(textos)
    if nombre not in texto:
        return None

    coincidencias = PORCENTAJE.findall(texto)
    if not coincidencias:
        return None
    if len(coincidencias) != 1:
        raise ValueError(f"Se declara más de un porcentaje de {nombre} en fila {fila}")

    try:
        porcentaje = Decimal(coincidencias[0].replace(",", "."))
    except InvalidOperation as error:
        raise ValueError(f"Porcentaje de {nombre} no válido en fila {fila}") from error
    if not porcentaje.is_finite() or porcentaje < 0:
        raise ValueError(f"Porcentaje de {nombre} no válido en fila {fila}")
    return porcentaje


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

    libro = abrir_libro(ruta)

    try:

        hoja = libro.active

        encabezado, columnas = buscar_encabezado(hoja)

        datos = leer_encabezado(
            hoja,
            encabezado
        )

        partidas = []
        codigos = set()
        total_neto = None
        porcentajes = {"gastos generales": None, "utilidades": None}

        for fila in range(
            encabezado + 1,
            hoja.max_row + 1
        ):

            def obtener(nombre):

                valor = hoja.cell(
                    fila,
                    columnas[nombre]
                ).value

                # Una celda con solo espacios esta en blanco.

                if isinstance(valor, str) and not valor.strip():
                    return None

                return valor

            codigo = obtener("item")
            descripcion = obtener("partida")
            unidad = obtener("unidad")
            cantidad = obtener("cantidad")
            precio = obtener("precio unitario")
            total_fila = obtener("total")

            valores_fila = [
                celda.value
                for celda in hoja[fila]
            ]

            textos = [
                normalizar(valor).rstrip(":")
                for valor in valores_fila
            ]

            for nombre in porcentajes:
                porcentaje = leer_porcentaje(textos, nombre, fila)
                if porcentaje is None:
                    continue
                if porcentajes[nombre] is not None:
                    raise ValueError(f"Existe más de una declaración del porcentaje de {nombre}")
                porcentajes[nombre] = porcentaje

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

                total_neto = leer_numero(
                    entero_chileno, total_fila, "TOTAL NETO", fila
                )

                continue

            # Ignorar partidas incluidas en gastos generales.

            if any(
                INCLUIDO_EN_GASTOS.search(texto)
                for texto in textos
            ):

                continue

            # Ignorar partidas cuyo precio esta incluido en otra.

            if INCLUIDO.match(normalizar(
                cantidad if precio is None else precio
            )):

                continue

            # Ignorar filas completamente vacias.

            if all(
                not texto
                for texto in textos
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
                    f"Codigo duplicado en fila {fila}: {codigo}"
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

                cantidad=leer_numero(
                    numero_chileno, cantidad, "Cantidad", fila
                ),

                precio_unitario=leer_numero(
                    entero_chileno, precio, "Precio unitario", fila
                ),

                celda_origen=(
                    f"{hoja.title}!{origen}"
                )

            )

            partidas.append(partida)
            codigos.add(codigo)

        if not partidas:

            raise ValueError(
                "El presupuesto del contrato no contiene partidas"
            )

        if total_neto is None:

            raise ValueError(
                "No se encontro la fila TOTAL NETO"
            )

        faltan_porcentajes = [
            nombre
            for nombre, porcentaje in porcentajes.items()
            if porcentaje is None
        ]
        if faltan_porcentajes:
            raise ValueError(
                "Falta declarar el porcentaje de "
                f"{' y '.join(faltan_porcentajes)}"
            )

        gastos_generales_porcentaje = porcentajes["gastos generales"]
        utilidades_porcentaje = porcentajes["utilidades"]

        return ContratoLeido(

            partidas=partidas,

            total_neto=total_neto,

            gastos_generales_porcentaje=gastos_generales_porcentaje,

            utilidades_porcentaje=utilidades_porcentaje,

            mandante=datos["mandante"],

            proyecto=datos["proyecto"],

            direccion=datos["direccion"]

        )

    finally:

        libro.close()


def leer_contrato(ruta):

    return leer_presupuesto(ruta).partidas
