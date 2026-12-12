import base64

from fastapi.testclient import TestClient

import app.main as m
from app.nube import momento_informe


def test_momento_del_nombre_del_pdf():
    u = "https://ak-static.cms.nba.com/referee/injury/Injury-Report_2026-12-11_09_15PM.pdf"
    assert momento_informe(u).isoformat() == "2026-12-11T21:15:00-05:00"


def test_contrasena_y_token(monkeypatch):
    monkeypatch.setenv("CLAVE_WEB", "secreta")
    monkeypatch.setenv("TOKEN_ACTUALIZAR", "tok")
    c = TestClient(m.app)
    assert c.get("/").status_code == 401
    ok = {"Authorization": "Basic " + base64.b64encode(b"x:secreta").decode()}
    mal = {"Authorization": "Basic " + base64.b64encode(b"x:otra").decode()}
    assert c.get("/", headers=ok).status_code == 200
    assert c.get("/", headers=mal).status_code == 401
    assert c.get("/api/actualizar?token=malo").status_code == 404  # sin pedir contraseña web


def test_sin_clave_configurada_la_web_es_abierta(monkeypatch):
    monkeypatch.delenv("CLAVE_WEB", raising=False)
    monkeypatch.delenv("TOKEN_ACTUALIZAR", raising=False)
    c = TestClient(m.app)
    assert c.get("/").status_code == 200
    assert c.get("/api/actualizar").status_code == 404  # desactivado sin token
