import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client(tmp_path):
    static = tmp_path / "static"
    (static / "assets").mkdir(parents=True)
    (static / "index.html").write_text("<h1>I Have a Quest</h1>")
    (static / "assets" / "index-abc123.js").write_text("export {}")
    (tmp_path / "secret.txt").write_text("private")
    return TestClient(create_app(static_dir=static))


@pytest.mark.parametrize("path", ["/", "/quests/42"])
def test_pages_load_the_vue_app(client, path):
    response = client.get(path)

    assert response.status_code == 200
    assert "I Have a Quest" in response.text
    assert response.headers["cache-control"] == "no-cache"


def test_hashed_assets_are_cached(client):
    response = client.get("/assets/index-abc123.js")

    assert response.status_code == 200
    assert "immutable" in response.headers["cache-control"]


@pytest.mark.parametrize("path", ["/api/nope", "/assets/missing.js", "/%2e%2e/secret.txt"])
def test_missing_paths_return_404(client, path):
    assert client.get(path).status_code == 404
