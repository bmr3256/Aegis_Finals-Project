
import pytest
import api


@pytest.fixture()
def client():
    api.ITEMS.clear()
    api.NEXT_ID = 1

    api.app.config["TESTING"] = True

    with api.app.test_client() as client:
        yield client


def test_health_endpoint(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_get_empty_items(client):
    response = client.get("/api/items")

    assert response.status_code == 200
    assert response.get_json() == []


def test_create_item(client):
    response = client.post("/api/items", json={
        "name": "Login Feature",
        "description": "Add developer authentication"
    })

    assert response.status_code == 201
    assert response.get_json()["name"] == "Login Feature"


def test_create_item_without_name(client):
    response = client.post("/api/items", json={
        "description": "An item without a name"
    })

    assert response.status_code == 400


def test_get_existing_item(client):
    client.post("/api/items", json={"name": "Dashboard"})

    response = client.get("/api/items/1")

    assert response.status_code == 200
    assert response.get_json()["name"] == "Dashboard"


def test_update_item(client):
    client.post("/api/items", json={"name": "Old Name"})

    response = client.put("/api/items/1", json={
        "name": "Updated Name"
    })

    assert response.status_code == 200
    assert response.get_json()["name"] == "Updated Name"


def test_delete_item(client):
    client.post("/api/items", json={"name": "Temporary Item"})

    response = client.delete("/api/items/1")

    assert response.status_code == 200
    assert client.get("/api/items/1").status_code == 404


def test_item_not_found(client):
    response = client.get("/api/items/999")

    assert response.status_code == 404
