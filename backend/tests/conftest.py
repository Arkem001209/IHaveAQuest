import os
from datetime import datetime
from pathlib import Path
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text

from app import clock
from app.db import make_engine
from app.main import create_app
from app.settings import database_url

BACKEND = Path(__file__).resolve().parent.parent
MELBOURNE = ZoneInfo("Australia/Melbourne")
SETUP_CODE = "a-setup-code-for-tests"
PASSWORD = "correct horse battery"


@pytest.fixture(scope="session")
def engine():
    """A real Postgres, with its tables made by the migrations. Every test empties it."""
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.fail("Set TEST_DATABASE_URL to an empty Postgres database. See the README.")
    before = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = url
    os.environ["SETUP_CODE"] = SETUP_CODE
    command.upgrade(Config(BACKEND / "alembic.ini"), "head")
    engine = make_engine(database_url())
    yield engine
    engine.dispose()
    if before is None:
        del os.environ["DATABASE_URL"]
    else:
        os.environ["DATABASE_URL"] = before


class Clock:
    def __init__(self):
        self.set("2026-12-15 12:00")

    def set(self, melbourne_time: str):
        self.time = datetime.fromisoformat(melbourne_time).replace(tzinfo=MELBOURNE)


@pytest.fixture
def at(monkeypatch):
    """Sets the time, given as Melbourne time."""
    fake = Clock()
    monkeypatch.setattr(clock, "now", lambda: fake.time)
    return fake


@pytest.fixture
def app(engine, at, tmp_path):
    with engine.begin() as connection:
        connection.execute(text('TRUNCATE household, "user" RESTART IDENTITY CASCADE'))
    app = create_app(static_dir=tmp_path / "not-built")
    with TestClient(app):
        yield app


class Partner:
    """One signed-in person, using the app the way a phone does."""

    def __init__(self, app, path, **body):
        self.http = TestClient(app, base_url="https://testserver")
        response = self.http.post(f"/api/auth/{path}", json={"password": PASSWORD, **body})
        assert response.status_code == 201, response.text
        self.me = response.json()
        self.id = self.me["user"]["id"]

    def get(self, path):
        response = self.http.get(f"/api{path}")
        assert response.status_code == 200, response.text
        return response.json()

    def ask(self, title="Get oat milk", together=False, **details):
        body = {"request_id": str(uuid4()), "title": title, "together": together, **details}
        response = self.http.post("/api/quests", json=body)
        assert response.status_code == 201, response.text
        return response.json()

    def try_to(self, action, quest, **body):
        return self.http.post(
            f"/api/quests/{quest['id']}/{action}", json={"version": quest["version"], **body}
        )

    def does(self, action, quest, **body):
        response = self.try_to(action, quest, **body)
        assert response.is_success, response.text
        return response.json()

    def try_to_answer(self, answer, quest):
        return self.http.post(
            f"/api/changes/{quest['change']['id']}/{answer}", json={"version": quest["version"]}
        )

    def answers(self, answer, quest):
        response = self.try_to_answer(answer, quest)
        assert response.is_success, response.text
        return response.json()

    def scores(self):
        board = self.get("/leaderboard")
        return {score["user_id"]: score["points"] for score in board["this_month"]["scores"]}


@pytest.fixture
def sam(app):
    return Partner(app, "signup", setup_code=SETUP_CODE, name="Sam", email="sam@example.com")


@pytest.fixture
def alex(app, sam):
    return Partner(
        app, "join", invite_code=sam.me["invite_code"], name="Alex", email="alex@example.com"
    )
