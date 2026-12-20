"""Lee las reglas de multa, aumento y garantía en las bases. El modelo propone; el código comprueba."""

import re
import unicodedata

from agent.prompts import construir_prompt_bases
from agent.provider import ErrorProveedor, ProveedorIA, RespuestaInvalida
from agent.validator import buscar_paginas, compactar, paginas_compactas, sin_tildes
from domain.bases import NOMBRES_REGLAS, UNIDADES, Bases, NombreRegla, ReglaBases, Unidad
from domain.modelos import Cita, Modelo

PALABRAS = {
    "un": 1, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9,
    "diez": 10, "quince": 15, "veinte": 20, "veinticinco": 25, "treinta": 30,
}  # fmt: skip
UNIDAD_EN_TEXTO: dict[Unidad, str] = {
    "días": r"(?:primeros\s+)?dias\b",
    "‰": r"(?:‰|por\s+mil\b)",
    "%": r"(?:%|por\s+ciento\b)",
}


class ReglaExtraida(Modelo):
    nombre: NombreRegla
    valor: float | None = None
    fragmento: str | None = None
    pagina: int | None = None


class ResultadoBases(Modelo):
    reglas: list[ReglaExtraida]


def leer_reglas(proveedor: ProveedorIA, paginas: list[str]) -> Bases:
    """Usa el modelo dos veces como máximo. Si falla, no lanza: las reglas quedan sin valor y con el error."""
    prompt = construir_prompt_bases(paginas)
    try:
        try:
            resultado = proveedor.generar(prompt, ResultadoBases)
        except RespuestaInvalida:
            resultado = proveedor.generar(prompt, ResultadoBases)
    except ErrorProveedor as error:
        detalle = "No se pudieron leer las bases."
        return Bases(
            error=str(error), reglas=[ReglaBases(nombre=n, unidad=UNIDADES[n], detalle=detalle) for n in NOMBRES_REGLAS]
        )
    textos = paginas_compactas(paginas)
    return Bases(
        reglas=[_comprobar(n, [r for r in resultado.reglas if r.nombre == n], textos) for n in NOMBRES_REGLAS]
    )


def _comprobar(nombre: NombreRegla, propuestas: list[ReglaExtraida], textos: list[tuple[int | None, str]]) -> ReglaBases:
    unidad = UNIDADES[nombre]
    validas: list[ReglaBases] = []
    detalle = "Las bases no la indican."
    for propuesta in propuestas:
        fragmento = (propuesta.fragmento or "").strip()
        if propuesta.valor is None:
            continue
        if not fragmento:
            detalle = "El agente no entregó una cita que la respalde."
            continue
        encontradas = buscar_paginas(textos, compactar(fragmento))
        if not encontradas:
            detalle = "La cita que entregó el agente no está en las bases."
            continue
        if propuesta.valor not in _valores(fragmento, unidad) or (unidad == "días" and not _dias_validos(propuesta.valor)):
            detalle = "El valor que entregó el agente no aparece en su cita."
            continue
        pagina = propuesta.pagina if propuesta.pagina in encontradas else encontradas[0]
        validas.append(ReglaBases(
            nombre=nombre,
            unidad=unidad,
            valor=propuesta.valor,
            cita=Cita(documento="bases", fragmento=fragmento, pagina=pagina),
        ))
    if len({r.valor for r in validas}) > 1:
        return ReglaBases(nombre=nombre, unidad=unidad, detalle="Las bases muestran más de un valor. Revísalas.")
    return validas[0] if validas else ReglaBases(nombre=nombre, unidad=unidad, detalle=detalle)


def _valores(fragmento: str, unidad: Unidad) -> set[float]:
    """Números del texto, en cifras o palabras, que llevan esa unidad: 1 ‰ no respalda 1 %."""
    texto = sin_tildes(unicodedata.normalize("NFKC", fragmento))
    final = rf"\s*{UNIDAD_EN_TEXTO[unidad]}"
    cifras = re.findall(rf"(?<![\d.,])(\d+(?:[.,]\d+)?)\)?{final}", texto)
    palabras = re.findall(rf"\b({'|'.join(PALABRAS)})\b{final}", texto)
    return {float(c.replace(",", ".")) for c in cifras} | {float(PALABRAS[p]) for p in palabras}


def _dias_validos(valor: float) -> bool:
    return valor >= 1 and valor == int(valor)
