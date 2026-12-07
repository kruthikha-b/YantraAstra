"""
Test Flask backend integration with frontend static build and REST endpoints.
"""

import pytest
from backend.app import create_app


@pytest.fixture
def client():
    app = create_app("testing")
    with app.test_client() as client:
        yield client


def test_health_endpoint(client):
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    data = res.get_json()
    assert data["status"] == "ok"


def test_frontend_spa_serving(client):
    # Verify that the root route serves the compiled React HTML
    res = client.get("/")
    assert res.status_code == 200
    assert b"YANTRAASTRA" in res.data or b"html" in res.data.lower()


def test_api_not_found_returns_json(client):
    res = client.get("/api/v1/nonexistent-route")
    assert res.status_code == 404
    data = res.get_json()
    assert "error" in data
