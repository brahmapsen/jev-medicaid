import pytest
from fastapi.testclient import TestClient
from app.core.config import Settings
from app.main import create_app


@pytest.fixture
def client():
    return TestClient(create_app(Settings(_env_file=None)))


def test_liveness_and_stage_boundary(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "CoverageSignal AI", "stage": 4, "demoOnly": True}
    assert client.get("/api/v1/cases").status_code == 503
    assert "/api/v1/cases" in client.get("/openapi.json").json()["paths"]
    assert client.get("/docs").status_code == 200


@pytest.mark.parametrize("origin,allowed", [("https://cvrgweb.vercel.app", True), ("http://localhost:3000", True), ("https://untrusted.example", False)])
def test_cors_boundary(client, origin, allowed):
    response = client.options("/health", headers={"Origin": origin, "Access-Control-Request-Method": "GET"})
    assert (response.headers.get("access-control-allow-origin") == origin) is allowed
    assert response.status_code == (200 if allowed else 400)


def test_non_demo_startup_rejected():
    with pytest.raises(RuntimeError, match="synthetic demo"):
        create_app(Settings(demo_mode=False, _env_file=None))
