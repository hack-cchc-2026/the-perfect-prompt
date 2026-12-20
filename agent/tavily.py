"""Búsqueda de referencias de precios con Tavily; nunca entrega la clave al navegador."""

import os
import re
from urllib.parse import urlsplit

import httpx
from dotenv import load_dotenv

ENDPOINT = "https://api.tavily.com/search"
TIEMPO_LIMITE = 15.0
MAX_RESULTADOS = 5
MAX_FRAGMENTO = 1200
MAX_TITULO = 300

MONTO = r"(?:\d{1,3}(?:[.,]\d{3})+|\d{4,}|\d{1,3})"
MONEDA = r"CLP|pesos?\s+chilenos?|US\$|USD|EUR|€|UF|\$"
PRECIO_ANTES = re.compile(
    rf"(?P<moneda>{MONEDA})\s*\$?\s*(?P<monto>{MONTO})(?!\d|[.,]\d)",
    re.IGNORECASE,
)
PRECIO_DESPUES = re.compile(
    rf"(?<![\d.,])(?P<monto>{MONTO})(?!\d|[.,]\d)\s*(?P<moneda>CLP|pesos?\s+chilenos?|USD|EUR|UF)\b",
    re.IGNORECASE,
)


class TavilyNoConfigurado(RuntimeError):
    """Falta la clave local de Tavily."""


class ErrorTavily(RuntimeError):
    """Tavily no pudo completar una búsqueda válida."""


def buscar_productos(
    consulta: str,
    *,
    api_key: str | None = None,
    cliente: httpx.Client | None = None,
) -> list[dict]:
    """Busca hasta cinco referencias en Chile y devuelve solo datos para mostrar."""
    load_dotenv()
    clave = (api_key or os.getenv("TAVILY_API_KEY") or "").strip()
    if not clave:
        raise TavilyNoConfigurado("Falta TAVILY_API_KEY en .env.")

    consulta = consulta.strip()
    solicitud = {
        "query": consulta,
        "search_depth": "basic",
        "topic": "general",
        "max_results": MAX_RESULTADOS,
        "include_answer": False,
        "include_raw_content": False,
        "include_images": False,
        "country": "chile",
        "language": "es",
    }

    try:
        if cliente is not None:
            respuesta = cliente.post(
                ENDPOINT,
                headers={"Authorization": f"Bearer {clave}"},
                json=solicitud,
                timeout=TIEMPO_LIMITE,
            )
        else:
            with httpx.Client(timeout=TIEMPO_LIMITE) as sesion:
                respuesta = sesion.post(
                    ENDPOINT,
                    headers={"Authorization": f"Bearer {clave}"},
                    json=solicitud,
                )
    except httpx.TimeoutException:
        raise ErrorTavily("La búsqueda en Tavily tardó demasiado. Intenta de nuevo.") from None
    except httpx.HTTPError:
        raise ErrorTavily("No hay conexión con Tavily. Revisa la red e intenta de nuevo.") from None

    if respuesta.status_code in (401, 403):
        raise ErrorTavily("Tavily rechazó la clave. Revisa TAVILY_API_KEY.")
    if respuesta.status_code == 429:
        raise ErrorTavily("Se alcanzó el límite de búsquedas de Tavily. Intenta más tarde.")
    if respuesta.status_code >= 500:
        raise ErrorTavily("Tavily no está disponible en este momento.")
    if respuesta.status_code >= 400:
        raise ErrorTavily("Tavily rechazó la búsqueda. Revisa el producto e intenta de nuevo.")

    try:
        datos = respuesta.json()
    except ValueError:
        raise ErrorTavily("Tavily respondió con un formato inválido.") from None
    if not isinstance(datos, dict) or not isinstance(datos.get("results"), list):
        raise ErrorTavily("Tavily respondió con un formato inválido.")

    return [
        resultado
        for item in datos["results"][:MAX_RESULTADOS]
        if (resultado := _resultado_publico(item)) is not None
    ]


def _resultado_publico(item) -> dict | None:
    if not isinstance(item, dict):
        return None

    titulo = _texto(item.get("title"), MAX_TITULO)
    url = _url_publica(item.get("url"))
    fragmento = _texto(item.get("content"), MAX_FRAGMENTO)
    if not titulo or not url:
        return None

    precio_mencionado, monto_detectado, moneda_detectada = _detectar_precio(
        f"{titulo} {fragmento}"
    )
    return {
        "titulo": titulo,
        "url": url,
        "fragmento": fragmento,
        "precio_mencionado": precio_mencionado,
        "monto_detectado": monto_detectado,
        "moneda_detectada": moneda_detectada,
    }


def _detectar_precio(texto: str) -> tuple[str | None, int | None, str | None]:
    coincidencias = [
        *PRECIO_ANTES.finditer(texto),
        *PRECIO_DESPUES.finditer(texto),
    ]
    if not coincidencias:
        return None, None, None

    coincidencia = min(coincidencias, key=lambda match: match.start())
    moneda = coincidencia.group("moneda").casefold()
    monto_texto = coincidencia.group("monto")
    if moneda in ("clp", "peso chileno", "pesos chilenos"):
        moneda_detectada = "CLP"
        monto_detectado = int(re.sub(r"[.,]", "", monto_texto))
    elif moneda == "$":
        moneda_detectada = "Por confirmar"
        monto_detectado = int(re.sub(r"[.,]", "", monto_texto))
    else:
        moneda_detectada = moneda.upper()
        monto_detectado = None

    return coincidencia.group(0).strip(), monto_detectado, moneda_detectada


def _texto(valor, maximo: int) -> str:
    return valor.strip()[:maximo] if isinstance(valor, str) else ""


def _url_publica(valor) -> str | None:
    if not isinstance(valor, str) or len(valor) > 2048:
        return None
    url = valor.strip()
    try:
        partes = urlsplit(url)
        if partes.scheme not in ("http", "https") or not partes.hostname:
            return None
        if partes.username is not None or partes.password is not None:
            return None
    except ValueError:
        return None
    return url
