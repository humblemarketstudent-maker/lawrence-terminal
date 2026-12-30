from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoints():
    for path in ("/api/health", "/health"):
        response = client.get(path)
        assert response.status_code == 200
        body = response.json()
        assert body["ok"] is True
        assert body["service"] == "option-terminal"
        assert body["name"] == "Option Terminal"
        assert "ibkr" in body
        assert body["ibkr"]["connected"] in {True, False}


def test_one_panel_returns_without_loading_the_whole_board():
    response = client.get("/api/panel/HSI")
    assert response.status_code == 200
    body = response.json()
    assert body["underlying"]["id"] == "HSI"
    assert "quote" in body
    assert "options" in body
    assert "ibkr" in body


def test_resolve_bare_codes():
    assert client.get("/api/resolve", params={"q": "700"}).json()["id"] == "0700.HK"
    assert client.get("/api/resolve", params={"q": "5"}).json()["id"] == "0005.HK"
    missing = client.get("/api/resolve", params={"q": "AAPL"})
    assert missing.status_code == 404
