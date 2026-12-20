"""Encuentra en un texto los números que llevan una unidad, en cifras o en palabras."""

import re
import unicodedata
from typing import NamedTuple

from domain.bases import Unidad

PALABRAS = {
    "cero": 0, "un": 1, "uno": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7,
    "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12, "trece": 13, "catorce": 14, "quince": 15,
    "dieciseis": 16, "diecisiete": 17, "dieciocho": 18, "diecinueve": 19, "veinte": 20, "veintiun": 21,
    "veintiuno": 21, "veintidos": 22, "veintitres": 23, "veinticuatro": 24, "veinticinco": 25, "veintiseis": 26,
    "veintisiete": 27, "veintiocho": 28, "veintinueve": 29, "treinta": 30, "cuarenta": 40, "cincuenta": 50,
    "sesenta": 60, "setenta": 70, "ochenta": 80, "noventa": 90, "cien": 100,
}  # fmt: skip
ORDINALES = {
    "segundo": 2, "tercer": 3, "cuarto": 4, "quinto": 5, "sexto": 6, "septimo": 7, "octavo": 8, "noveno": 9,
    "decimo": 10, "decimoquinto": 15, "vigesimo": 20, "trigesimo": 30,
}  # fmt: skip

# Lo que no se sabe interpretar también cuenta como número: "ciento cinco" no es 5.
_PALABRA = rf"(?:{'|'.join(sorted(PALABRAS, key=len, reverse=True))}|medio|ciento|\w*cientos|quinientos|mil)\b"
_EN_PALABRAS = rf"\b{_PALABRA}(?:\s+(?:(?:y|coma|punto)\s+)?{_PALABRA})*"
_NUMERO = rf"(?:(?<![\d.,/])\d+(?:[.,]\d+)*|{_EN_PALABRAS})"
_UNIDADES: dict[Unidad, str] = {
    "días": r"(?:primeros\s+)?dias\b",
    "‰": r"(?:‰|por\s+mil\b)",
    "%": r"(?:%|por\s+cien(?:to)?\b)",
}
_FRACCION_POR_MIL = re.compile(r"(?<![\d.,/])(\d+(?:,\d+)?)\s*/\s*1\.?000(?![\d])")
_HASTA_EL_DIA = re.compile(rf"\bhasta\s+el\s+({'|'.join(ORDINALES)})\s+dia\b")


class Cantidad(NamedTuple):
    valor: float
    inicio: int
    fin: int


def plegar(texto: str) -> str:
    """Minúsculas sin tildes, con el mismo largo: las posiciones sirven en ambos textos."""
    return "".join(unicodedata.normalize("NFD", c)[0].lower()[0] for c in texto)


def buscar_cantidades(texto: str, unidad: Unidad) -> list[Cantidad]:
    """`texto` viene de `plegar`. Toma el número completo; si no lo entiende, lo omite."""
    encontradas = []
    for m in re.finditer(rf"({_NUMERO})(?:\s*\(\s*({_NUMERO})\s*\))?\s*{_UNIDADES[unidad]}", texto):
        # "5 (cinco) días": si la cifra y la palabra no coinciden, no se elige una.
        valores = {_leer(numero) for numero in m.groups() if numero}
        if len(valores) == 1 and None not in valores:
            encontradas.append(Cantidad(valores.pop(), m.start(), m.end()))
    if unidad == "‰":
        encontradas += [
            Cantidad(float(m[1].replace(",", ".")), m.start(), m.end()) for m in _FRACCION_POR_MIL.finditer(texto)
        ]
    if unidad == "días":
        encontradas += [Cantidad(ORDINALES[m[1]], m.start(), m.end()) for m in _HASTA_EL_DIA.finditer(texto)]
    return encontradas


def _leer(numero: str) -> float | None:
    if not numero[0].isdigit():
        return _leer_palabras(numero.split())
    if re.fullmatch(r"[1-9]\d{0,2}(\.\d{3})+", numero):  # Punto de miles.
        return float(numero.replace(".", ""))
    return float(numero.replace(",", ".")) if re.fullmatch(r"\d+([.,]\d+)?", numero) else None


def _leer_palabras(palabras: list[str]) -> float | None:
    if len(palabras) > 1 and palabras[0] == "un" and palabras[1] not in ("y", "coma", "punto"):
        palabras = palabras[1:]  # Artículo: "un treinta por ciento".
    match palabras:
        case ["medio"]:
            return 0.5
        case [entero] if entero in PALABRAS:
            return float(PALABRAS[entero])
        case [*entero, "y", "medio"]:
            valor = _leer_palabras(entero)
            return None if valor is None or valor % 1 else valor + 0.5
        case [*entero, "coma" | "punto", decimal] if decimal in PALABRAS:
            valor = _leer_palabras(entero)
            return None if valor is None or valor % 1 else float(f"{int(valor)}.{PALABRAS[decimal]}")
        case [decena, "y", unidad] if decena in PALABRAS and unidad in PALABRAS:
            d, u = PALABRAS[decena], PALABRAS[unidad]
            return float(d + u) if 30 <= d < 100 and 1 <= u <= 9 else None
    return None
