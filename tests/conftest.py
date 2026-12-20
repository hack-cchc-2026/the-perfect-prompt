import pytest


@pytest.fixture(autouse=True)
def sin_env_local(monkeypatch):
    """Los tests no dependen del .env de quien los corre. Vacías, `load_dotenv` no las reemplaza."""
    for variable in ("GEMINI_API_KEY", "GEMINI_MODEL", "RESPUESTA_GRABADA", "TAVILY_API_KEY"):
        monkeypatch.setenv(variable, "")
