import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.settings import MissingSetting, load_settings

URL = "postgresql://someone:secret@example.com/quest?sslmode=require"


@pytest.mark.parametrize("missing", ["DATABASE_URL", "SETUP_CODE"])
def test_the_app_refuses_to_start_without_a_setting(monkeypatch, missing):
    monkeypatch.setenv("DATABASE_URL", URL)
    monkeypatch.setenv("SETUP_CODE", "long-enough-code")
    monkeypatch.delenv(missing)

    with pytest.raises(MissingSetting, match=missing), TestClient(create_app()):
        pass


def test_a_short_setup_code_is_refused(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", URL)
    monkeypatch.setenv("SETUP_CODE", "short")

    with pytest.raises(MissingSetting, match="12 characters"):
        load_settings()


@pytest.mark.parametrize("scheme", ["postgres", "postgresql"])
def test_database_url_gets_the_driver(monkeypatch, scheme):
    monkeypatch.setenv("DATABASE_URL", URL.replace("postgresql", scheme))
    monkeypatch.setenv("SETUP_CODE", "long-enough-code")

    settings = load_settings()

    assert settings.database_url == URL.replace("postgresql", "postgresql+psycopg")
    assert "secret" not in repr(settings)
