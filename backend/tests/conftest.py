import pytest
from app import create_app
from app.extensions import db
from app.seed import seed_database
from app.utils.security import reset_rate_limits


@pytest.fixture()
def app():
    reset_rate_limits()
    application = create_app("testing")
    with application.app_context():
        db.create_all()
        seed_database()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def login_as(client, identifier: str, password: str = "FarmConnect@2026") -> dict:
    resp = client.post("/api/v1/auth/login", json={"identifier": identifier, "password": password})
    assert resp.status_code == 200, resp.get_json()
    data = resp.get_json()["data"]
    return {
        "token": data["token"],
        "user": data["user"],
        "headers": {"Authorization": f"Bearer {data['token']}"},
    }
