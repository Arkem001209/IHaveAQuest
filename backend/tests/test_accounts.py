from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.reset_password import reset_password
from tests.conftest import PASSWORD, SETUP_CODE


@pytest.fixture
def stranger(app):
    return TestClient(app, base_url="https://testserver")


def sign_up(http, **changes):
    body = {
        "setup_code": SETUP_CODE,
        "name": "Sam",
        "email": "sam@example.com",
        "password": PASSWORD,
    }
    return http.post("/api/auth/signup", json=body | changes)


def join(http, code, **changes):
    body = {
        "invite_code": code,
        "name": "Alex",
        "email": "alex@example.com",
        "password": PASSWORD,
    }
    return http.post("/api/auth/join", json=body | changes)


def sign_in(http, password=PASSWORD, email="sam@example.com"):
    return http.post("/api/auth/login", json={"email": email, "password": password})


def test_first_account_needs_the_setup_code(stranger):
    assert stranger.get("/api/auth/state").json() == {"needs_first_account": True}
    assert sign_up(stranger, setup_code="wrong").status_code == 403

    response = sign_up(stranger)

    assert response.status_code == 201
    assert response.json()["user"]["name"] == "Sam"
    assert response.json()["partner"] is None
    assert stranger.get("/api/auth/state").json() == {"needs_first_account": False}


def test_setup_code_stops_working_after_the_first_account(sam, stranger):
    assert sign_up(stranger, email="other@example.com").status_code == 409


def test_invite_code_works_once(sam, stranger, app):
    code = sam.me["invite_code"]

    response = join(stranger, f" {code.lower()} ")

    assert response.status_code == 201
    assert response.json()["partner"]["name"] == "Sam"
    me = sam.get("/me")
    assert me["partner"]["name"] == "Alex"
    assert me["invite_code"] is None
    late = TestClient(app, base_url="https://testserver")
    assert join(late, code, email="third@example.com").status_code == 403


def test_joining_needs_a_new_email(sam, stranger):
    response = join(stranger, sam.me["invite_code"], email="SAM@example.com")

    assert response.status_code == 409
    assert sam.get("/me")["invite_code"] == sam.me["invite_code"]


@pytest.mark.parametrize(
    "bad", [{"password": "too short"}, {"email": "not an email"}, {"name": "   "}]
)
def test_sign_up_checks_details(stranger, bad):
    assert sign_up(stranger, **bad).status_code == 422


def test_sign_in_and_out(sam, stranger):
    assert stranger.get("/api/me").status_code == 401
    assert sign_in(stranger, email=" Sam@Example.com ").status_code == 200
    assert stranger.get("/api/me").json()["user"]["name"] == "Sam"

    assert stranger.post("/api/auth/logout").status_code == 204
    assert stranger.get("/api/me").status_code == 401
    assert sam.get("/me")["user"]["name"] == "Sam"


def test_signing_out_ends_the_session_on_the_server(sam, stranger):
    sign_in(stranger)
    cookie = dict(stranger.cookies)
    stranger.post("/api/auth/logout")

    stranger.cookies.update(cookie)

    assert stranger.get("/api/me").status_code == 401


def test_cookie_is_hidden_from_scripts_and_sent_only_over_https(sam, stranger):
    cookie = sign_in(stranger).headers["set-cookie"].lower()

    assert "httponly" in cookie
    assert "secure" in cookie
    assert "samesite=lax" in cookie


def test_using_the_app_keeps_you_signed_in(sam, at):
    for _ in range(4):
        at.time += timedelta(days=100)
        assert sam.get("/me")["user"]["name"] == "Sam"

    at.time += timedelta(days=181)
    assert sam.http.get("/api/me").status_code == 401


def test_wrong_passwords_are_slowed_down(sam, stranger, at):
    for _ in range(5):
        assert sign_in(stranger, "wrong password").status_code == 401

    refused = sign_in(stranger)
    assert refused.status_code == 429
    assert int(refused.headers["retry-after"]) >= 1

    at.time += timedelta(seconds=3)
    assert sign_in(stranger).status_code == 200


def test_wrong_invite_and_setup_codes_are_slowed_down(sam, stranger):
    for _ in range(5):
        assert join(stranger, "WRONG-0000").status_code == 403
        assert sign_up(stranger, setup_code="wrong").status_code == 403

    assert join(stranger, sam.me["invite_code"]).status_code == 429
    assert sign_up(stranger).status_code == 429


def test_reset_password_signs_out_everywhere(engine, sam, stranger):
    assert reset_password(engine, "Sam@example.com", "a brand new password") == "Sam"

    assert sam.http.get("/api/me").status_code == 401
    assert sign_in(stranger).status_code == 401
    assert sign_in(stranger, "a brand new password").status_code == 200


def test_reset_password_refuses_a_short_password_or_unknown_email(engine, sam):
    with pytest.raises(ValueError, match="characters"):
        reset_password(engine, "sam@example.com", "short")
    with pytest.raises(ValueError, match="No account"):
        reset_password(engine, "nobody@example.com", "a brand new password")
