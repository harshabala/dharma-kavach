from app.main import app


def test_health_does_not_require_database(client):
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "dharma-kavach"


def test_api_root(client):
    response = client.get("/api")
    assert response.status_code == 200
    assert "evidence first" in response.json()["principle"]


def test_app_title():
    assert app.title == "Dharma Kavach"
