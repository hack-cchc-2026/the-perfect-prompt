"""La base de la demo se puede sembrar y cada solicitud sembrada se arma con las reglas reales."""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import persistencia
from app.main import app

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import sembrar_demo  # noqa: E402


@pytest.fixture
def cliente(tmp_path, monkeypatch):
    ruta = tmp_path / "demo.sqlite3"
    monkeypatch.setattr(persistencia, "RUTA_DB", ruta)
    sembrar_demo.sembrar(ruta)
    return TestClient(app)


def historial(cliente):
    return {
        o["nombre"].split()[-1]: cliente.get(f"/obras/{o['id']}/analisis").json() for o in cliente.get("/obras").json()
    }


def test_cuatro_obras_con_sus_tres_documentos_y_la_demo_parte_por_quebrada_clara(cliente):
    obras = cliente.get("/obras").json()
    assert len(obras) == 4
    assert obras[0]["nombre"].endswith("Quebrada Clara")
    assert all([d["tipo"] for d in o["documentos"]] == ["contrato", "especificaciones", "bases"] for o in obras)


def test_siete_solicitudes_con_los_tres_estados_del_anexo_y_las_cuatro_recomendaciones(cliente):
    todas = [r for lista in historial(cliente).values() for r in lista]
    assert len(todas) == 7
    assert {r["anexo_estado"] for r in todas} == {"pendiente", "aprobado", "rechazado"}
    assert {r["recomendacion"] for r in todas} == {"faltan_datos", "no_conviene", "conviene_condiciones", "conviene"}


def test_las_solicitudes_sembradas_se_pueden_abrir_y_el_aprobado_trae_su_historial(cliente):
    for lista in historial(cliente).values():
        for r in lista:
            assert cliente.get(f"/analisis/{r['id']}").status_code == 200
    escenario = next(r for r in historial(cliente)["Clara"] if r["titulo"].startswith("Escenario"))
    assert escenario["anexo_estado"] == "aprobado"
    assert persistencia.cargar(escenario["id"])["historial"]


def test_sembrar_dos_veces_deja_lo_mismo_y_guarda_copia(tmp_path):
    ruta = tmp_path / "demo.sqlite3"
    sembrar_demo.sembrar(ruta)
    sembrar_demo.sembrar(ruta)
    assert len(list(tmp_path.glob("demo.sqlite3.respaldo-*"))) == 1
    assert len(persistencia.AlmacenAnalisis(ruta).listar_obras()) == 4
