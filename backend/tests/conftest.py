"""Fixtures de pytest con base de datos SQLite en memoria."""

import pytest
from app import create_app
from app.config import TestConfig
from app.extensions import db
from app.seed import seed_database


@pytest.fixture
def app():
    application = create_app(TestConfig)
    with application.app_context():
        db.create_all()
        seed_database()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def _login(client, email, password):
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200
    return resp.get_json()["token"]


@pytest.fixture
def admin_headers(client):
    token = _login(client, "admin@ferreteria.com", "admin123")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def seller_headers(client):
    token = _login(client, "vendedor@ferreteria.com", "vendedor123")
    return {"Authorization": f"Bearer {token}"}
