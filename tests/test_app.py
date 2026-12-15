
import pytest
from app import create_app


@pytest.fixture()
def client(tmp_path):
    db_path = tmp_path / "test.sqlite"
    app = create_app({
        "TESTING": True,
        "DATABASE": str(db_path),
        "SECRET_KEY": "test"
    })

    with app.test_client() as client:
        client.post("/login", data={
            "username": "developer1",
            "password": "devnetfinals1"
        })
        yield client


def test_homepage_loads(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Project Collaboration Dashboard" in response.data


def test_add_and_list_developer(client):
    response = client.post("/developers", json={
        "name": "Test Developer",
        "role": "Backend",
        "email": "test@example.com"
    })
    assert response.status_code == 200

    data = client.get("/api/developers").get_json()
    assert len(data) == 1
    assert data[0]["name"] == "Test Developer"


def test_duplicate_developer_email_rejected(client):
    payload = {
        "name": "A",
        "role": "QA",
        "email": "same@example.com"
    }

    client.post("/developers", json=payload)
    response = client.post("/developers", json=payload)

    assert response.status_code == 409


def test_feature_lifecycle(client):
    response = client.post("/features", json={
        "title": "Search",
        "priority": "High"
    })
    assert response.status_code == 200

    feature = client.get("/api/features").get_json()[0]
    assert feature["status"] == "Backlog"

    update = client.post(
        f"/features/{feature['id']}/update",
        json={"status": "Completed"}
    )
    assert update.status_code == 200

    assert client.get("/api/features").get_json()[0]["status"] == "Completed"


def test_invalid_feature_status_rejected(client):
    client.post("/features", json={"title": "Search"})

    feature = client.get("/api/features").get_json()[0]

    response = client.post(
        f"/features/{feature['id']}/update",
        json={"status": "Invalid"}
    )

    assert response.status_code == 400


def test_update_system_status(client):
    response = client.post("/system-status", json={
        "status": "Maintenance",
        "message": "Scheduled maintenance"
    })
    assert response.status_code == 200

    state = client.get("/api/system-status").get_json()
    assert state["status"] == "Maintenance"


def test_health_endpoint(client):
    assert client.get("/api/health").get_json()["status"] == "ok"


def test_dashboard_requires_login(tmp_path):
    app = create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "auth.sqlite"),
        "SECRET_KEY": "test"
    })

    client = app.test_client()
    response = client.get("/", follow_redirects=False)

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_valid_login_and_logout(tmp_path):
    app = create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "auth2.sqlite"),
        "SECRET_KEY": "test"
    })

    client = app.test_client()

    response = client.post("/login", data={
        "username": "developer1",
        "password": "devnetfinals1"
    })

    assert response.status_code == 302
    assert client.get("/").status_code == 200

    client.post("/logout")
    assert client.get("/", follow_redirects=False).status_code == 302


def test_invalid_login_rejected(tmp_path):
    app = create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "auth3.sqlite"),
        "SECRET_KEY": "test"
    })

    client = app.test_client()

    response = client.post("/login", data={
        "username": "developer1",
        "password": "wrong"
    }, follow_redirects=True)

    assert b"Invalid username or password" in response.data
    assert b"Project Collaboration Dashboard" not in response.data
