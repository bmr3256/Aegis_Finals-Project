
import pytest
from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True

    with app.test_client() as client:
        yield client


def test_home(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json["status"] == "running"


def test_health(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json["status"] == "healthy"


def test_features(client):
    response = client.get("/api/features")

    assert response.status_code == 200
    assert response.json["total"] >= 1


def test_team(client):
    response = client.get("/api/team")

    assert response.status_code == 200
    assert response.json["total"] >= 1


def test_hello(client):
    response = client.get("/api/hello?name=Bryan")

    assert response.status_code == 200
    assert response.json["message"] == "Hello, Bryan!"
