"""Comprueba la salida del modelo contra los documentos.

Corrige lo que el código puede resolver solo. Lo demás vuelve como `Duda`, que la persona
resuelve con un `PATCH`. La unidad distinta, la cantidad ausente y la ambigua no se marcan
aquí: las resuelve `domain.reglas.calcular`.
"""

import unicodedata

from domain.modelos import Cita, Duda, Partida, TrabajoExtraido

GLOBALES = {"gl", "glb", "global"}
NOMBRES = {"peticion": "la solicitud", "contrato": "el presupuesto del contrato", "especificaciones": "las especificaciones"}


class Documentos:
    """Textos contra los que se comprueban las citas. Una lista es un PDF, por página."""

    def __init__(
        self, partidas: list[Partida], peticion: str | list[str], especificaciones: list[str] | None = None
    ):
        self.partidas = {p.codigo: p for p in partidas}
        self._items = {p.codigo: compactar(f"{p.codigo} {p.descripcion} {p.unidad}") for p in partidas}
        self._textos = {
            "peticion": _paginas(peticion),
            "especificaciones": _paginas(especificaciones or []),
        }

    def items_con(self, fragmento: str) -> set[str]:
        buscado = compactar(fragmento)
        return {codigo for codigo, texto in self._items.items() if buscado in texto}

    def ubicar(self, cita: Cita) -> Cita | None:
        """La cita con su documento y página reales, o nada si el fragmento no está."""
        buscado = compactar(cita.fragmento)
        declarado = _documento(cita.documento)
        for documento in sorted(NOMBRES, key=lambda nombre: nombre != declarado):
            if documento == "contrato":
                if self.items_con(cita.fragmento):
                    return Cita(documento=documento, fragmento=cita.fragmento)
                continue
            paginas = [numero for numero, texto in self._textos[documento] if buscado in texto]
            if not paginas:
                paginas = self._entre_paginas(documento, buscado)
            if paginas:
                pagina = cita.pagina if cita.pagina in paginas else paginas[0]
                return Cita(documento=documento, fragmento=cita.fragmento, pagina=pagina)
        return None

    def _entre_paginas(self, documento: str, buscado: str) -> list[int]:
        """Página donde empieza un fragmento que sigue en la siguiente."""
        textos = self._textos[documento]
        inicio = "".join(texto for _, texto in textos).find(buscado)
        if inicio < 0:
            return []
        for numero, texto in textos:
            if inicio < len(texto):
                return [numero]
            inicio -= len(texto)
        return []


def revisar(trabajo: TrabajoExtraido, documentos: Documentos) -> tuple[TrabajoExtraido, list[Duda]]:
    """Devuelve el trabajo corregido y los errores que el código no puede resolver."""
    t = trabajo.model_copy(deep=True)
    errores = []

    codigo = (t.partida or "").strip().rstrip(".") or None
    if codigo is not None and codigo not in documentos.partidas:
        errores.append(Duda(
            tipo="calce", texto=f"El agente propuso el ítem {codigo}, que no existe en el presupuesto del contrato."
        ))
        codigo = None
    if codigo is not None and _es_global(documentos.partidas[codigo].unidad) and t.unidad and not _es_global(t.unidad):
        # Un precio cerrado por el conjunto no da un precio unitario: es precio convenido.
        t.motivo = f"{t.motivo} El ítem {codigo} es global y no da un precio por {t.unidad}."
        t.dudas = [d for d in t.dudas if d.tipo != "calce"]
        t.citas = [c for c in t.citas if _documento(c.documento) != "contrato"]
        codigo = None
    t.partida = codigo
    if t.cantidad is None:
        t.tipo_cantidad = "ambigua"

    citas = []
    for cita in t.citas:
        if not cita.fragmento.strip():
            continue
        ubicada = documentos.ubicar(cita)
        if ubicada is None:
            nombre = NOMBRES.get(_documento(cita.documento), "los documentos")
            errores.append(Duda(tipo="cita", texto=f"La cita «{cita.fragmento.strip()}» no está en {nombre}."))
        elif ubicada not in citas:
            citas.append(ubicada)

    if codigo is not None:
        citados = [documentos.items_con(c.fragmento) for c in citas if c.documento == "contrato"]
        if citados and not any(codigo in items for items in citados):
            errores.append(Duda(
                tipo="calce", texto=f"El texto citado del presupuesto del contrato no corresponde al ítem {codigo}."
            ))
        elif not citados:
            # El ítem existe, así que su descripción es una cita segura.
            citas.append(Cita(documento="contrato", fragmento=documentos.partidas[codigo].descripcion))

    if not any(c.documento == "peticion" for c in citas) and not any(e.tipo == "cita" for e in errores):
        errores.append(Duda(tipo="cita", texto="Falta una cita de la solicitud que respalde el trabajo."))

    t.citas = citas
    t.dudas = _sin_repetir(t.dudas)
    return t, errores


def marcar(trabajo: TrabajoExtraido, errores: list[Duda]) -> TrabajoExtraido:
    return trabajo.model_copy(update={"dudas": _sin_repetir(trabajo.dudas + errores)})


def compactar(texto: str) -> str:
    """Sin espacios ni saltos de línea; "m²" queda como "m2"."""
    return "".join(unicodedata.normalize("NFKC", texto).split())


def sin_tildes(texto: str) -> str:
    descompuesto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in descompuesto if unicodedata.category(c) != "Mn")


def _es_global(unidad: str) -> bool:
    return unidad.strip().lower().rstrip(".") in GLOBALES


def _documento(nombre: str) -> str:
    limpio = sin_tildes(nombre).strip()
    return next((d for d in NOMBRES if limpio.startswith(d)), limpio)


def _paginas(texto: str | list[str]) -> list[tuple[int | None, str]]:
    if isinstance(texto, str):
        return [(None, compactar(texto))]
    return [(numero, compactar(pagina)) for numero, pagina in enumerate(texto, 1)]


def _sin_repetir(dudas: list[Duda]) -> list[Duda]:
    return list({(d.tipo, d.texto): d for d in dudas if d.texto.strip()}.values())
