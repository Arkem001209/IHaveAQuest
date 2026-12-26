import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(static_dir=tmp_path / "not-built"))


def test_health_reports_ok(client, monkeypatch):
    monkeypatch.delenv("RENDER_GIT_COMMIT", raising=False)

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": "dev"}


def test_health_reports_the_deployed_commit(client, monkeypatch):
    monkeypatch.setenv("RENDER_GIT_COMMIT", "abc123")

    assert client.get("/api/health").json()["version"] == "abc123"
