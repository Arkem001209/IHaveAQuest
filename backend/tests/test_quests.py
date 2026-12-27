from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest

from tests.conftest import Partner


def test_a_quest_from_asked_to_thanked(sam, alex):
    quest = sam.ask("  Fix the shelf ", note="It wobbles", due_date="2026-12-20")
    assert (quest["title"], quest["status"], quest["seen"]) == ("Fix the shelf", "open", False)
    assert alex.get("/quests")[0]["waiting"] == "answer"
    assert sam.get("/quests")[0]["waiting"] is None

    quest = alex.does("accept", quest)
    quest = alex.does("done", quest)
    assert (quest["status"], quest["done_by_id"], quest["points"]) == ("done", alex.id, 2)
    assert sam.get(f"/quests/{quest['id']}")["waiting"] == "heart"

    quest = sam.does("heart", quest)

    assert quest["heart_sender_ids"] == [sam.id]
    assert [event["action"] for event in quest["history"]] == ["ask", "accept", "done", "heart"]
    assert alex.try_to("undo", quest).status_code == 409


def test_only_a_title_is_needed(sam, alex):
    quest = sam.ask("Plan our weekend away")

    assert (quest["note"], quest["due_date"], quest["place"]) == (None, None, None)


@pytest.mark.parametrize(
    "bad",
    [
        {"title": " "},
        {"title": "x" * 81},
        {"due_time": "10:00"},
        {"due_date": "2026-12-14"},
        {"due_date": "2026-12-15", "due_time": "11:59"},
        {"pin": {"latitude": 91, "longitude": 0}},
        {"place_id": 1, "pin": {"latitude": 0, "longitude": 0}},
    ],
)
def test_bad_details_are_refused(sam, bad):
    body = {"request_id": str(uuid4()), "title": "Quest", "together": False} | bad

    assert sam.http.post("/api/quests", json=body).status_code == 422


def test_asker_can_edit_until_it_is_accepted(sam, alex):
    quest = sam.ask("Get milk")
    edited = {"title": "Get oat milk", "together": True, "due_date": "2026-12-16"}

    def edit(version, **changes):
        body = edited | changes | {"version": version}
        return sam.http.patch(f"/api/quests/{quest['id']}", json=body)

    first = edit(1)
    assert first.status_code == 200
    assert (first.json()["title"], first.json()["together"]) == ("Get oat milk", True)
    assert edit(1).json()["version"] == first.json()["version"]
    assert edit(1, title="Something else").status_code == 409

    alex.does("accept", first.json())
    assert edit(3).status_code == 409


def test_decline_and_hand_back_carry_a_reason(sam, alex):
    declined = alex.does("decline", sam.ask(), reason="  I'm away  ")
    handed_back = alex.does("hand-back", alex.does("accept", sam.ask()))

    assert (declined["status"], declined["history"][-1]["reason"]) == ("declined", "I'm away")
    assert (handed_back["status"], handed_back["history"][-1]["reason"]) == ("declined", None)
    assert sam.scores() == {sam.id: 0, alex.id: 0}


def test_nobody_can_accept_details_they_have_not_seen(sam, alex):
    seen = sam.ask("Get milk")
    body = {"version": 1, "title": "Paint the house", "together": False}
    sam.http.patch(f"/api/quests/{seen['id']}", json=body)

    response = alex.try_to("accept", seen)

    assert response.status_code == 409
    latest = response.json()["detail"]["quest"]
    assert (latest["title"], latest["status"]) == ("Paint the house", "open")


def test_both_acting_at_once_lets_one_through(sam, alex):
    for _ in range(5):
        quest = sam.ask()
        with ThreadPoolExecutor() as pool:
            accept = pool.submit(alex.try_to, "accept", quest)
            cancel = pool.submit(sam.try_to, "cancel", quest)
            results = sorted([accept.result().status_code, cancel.result().status_code])

        assert results == [200, 409]
        assert sam.get(f"/quests/{quest['id']}")["version"] == 2


def test_double_taps_change_nothing(sam, alex):
    quest = sam.ask()
    accepted = alex.does("accept", quest)
    assert alex.does("accept", quest) == accepted

    with ThreadPoolExecutor() as pool:
        taps = [pool.submit(alex.try_to, "done", accepted) for _ in range(4)]
    assert {tap.result().json()["version"] for tap in taps} == {accepted["version"] + 1}
    assert alex.scores()[alex.id] == 2


def test_sending_a_new_quest_twice_creates_one(sam):
    body = {"request_id": str(uuid4()), "title": "Get milk", "together": False}

    with ThreadPoolExecutor() as pool:
        taps = [pool.submit(sam.http.post, "/api/quests", json=body) for _ in range(4)]

    assert len({tap.result().json()["id"] for tap in taps}) == 1
    assert len(sam.get("/quests")) == 1


def test_a_quest_is_new_until_the_other_person_opens_it(sam, alex):
    quest = sam.ask()

    assert sam.does("seen", quest)["seen"] is False
    opened = alex.does("seen", quest)

    assert opened["seen"] is True
    assert opened["version"] == quest["version"]


def test_together_quests(sam, alex):
    quest = sam.ask("Plan a picnic", together=True)
    assert sam.try_to("accept", quest).status_code == 409

    quest = sam.does("done", alex.does("accept", quest))
    quest = alex.does("undo", quest)
    quest = alex.does("done", quest)
    quest = sam.does("heart", quest)
    quest = alex.does("heart", quest)

    assert quest["heart_sender_ids"] == [sam.id, alex.id]
    assert sam.try_to("undo", quest).status_code == 409


def test_late_quests_stay_open_to_finish(sam, alex, at):
    quest = alex.does("accept", sam.ask(due_date="2026-12-16"))
    at.set("2026-12-20 09:00")

    late = alex.get(f"/quests/{quest['id']}")
    assert (late["status"], late["late"], late["points"]) == ("active", True, 1)

    done = alex.does("done", late)
    assert (done["late"], done["points"]) == (False, 1)


# Change requests


NEW_DATE = {"title": "Get oat milk", "due_date": "2026-12-20"}


@pytest.fixture
def active(sam, alex):
    return alex.does("accept", sam.ask("Get oat milk", due_date="2026-12-18"))


def test_a_change_applies_once_agreed(sam, alex, active):
    details = {
        "title": "Get oat milk",
        "note": "Two cartons",
        "due_date": "2026-12-20",
        "due_time": "17:00",
        "pin": {"latitude": -37.8, "longitude": 144.9},
    }
    asked = alex.does("changes", active, kind="change", details=details, reason="Working late")
    assert asked["due_date"] == "2026-12-18"
    assert asked["change"]["fields"] == ["note", "due_date", "due_time", "place"]
    assert asked["change"]["reason"] == "Working late"
    assert alex.try_to_answer("agree", asked).status_code == 409
    assert sam.get(f"/quests/{active['id']}")["waiting"] == "change"

    agreed = sam.answers("agree", asked)

    assert agreed["change"] is None
    assert (agreed["note"], agreed["due_date"]) == ("Two cartons", "2026-12-20")
    assert agreed["due_time"] == "17:00:00"
    assert agreed["place"]["latitude"] == -37.8


def test_a_change_can_remove_details(sam, alex, active):
    asked = sam.does("changes", active, kind="change", details={"title": "Get oat milk"})

    assert alex.answers("agree", asked)["due_date"] is None


def test_a_declined_change_leaves_the_quest_as_it_was(sam, alex, active):
    asked = alex.does("changes", active, kind="change", details=NEW_DATE)

    declined = sam.answers("decline", asked)

    assert (declined["status"], declined["due_date"]) == ("active", "2026-12-18")
    assert declined["change"] is None


def test_a_quest_has_one_change_waiting_and_its_asker_can_withdraw_it(sam, alex, active):
    asked = alex.does("changes", active, kind="change", details=NEW_DATE)
    assert sam.try_to("changes", asked, kind="cancel").status_code == 409
    assert sam.try_to_answer("withdraw", asked).status_code == 409

    withdrawn = alex.answers("withdraw", asked)

    assert withdrawn["change"] is None
    assert sam.does("changes", withdrawn, kind="cancel")["change"]["kind"] == "cancel"


def test_cancelling_an_active_quest_needs_agreement(sam, alex, active):
    assert sam.try_to("cancel", active).status_code == 409
    assert alex.try_to("changes", active, kind="cancel").status_code == 409

    asked = sam.does("changes", active, kind="cancel")
    assert asked["status"] == "active"

    assert alex.answers("agree", asked)["status"] == "cancelled"


@pytest.mark.parametrize("move", ["done", "hand-back"])
def test_finishing_or_handing_back_closes_a_waiting_change(sam, alex, active, move):
    asked = sam.does("changes", active, kind="change", details=NEW_DATE)

    finished = alex.does(move, asked)

    assert finished["change"] is None
    assert alex.try_to_answer("agree", asked).status_code == 409


def test_a_change_must_change_something(sam, alex, active):
    same = {"title": "Get oat milk", "due_date": "2026-12-18"}

    assert alex.try_to("changes", active, kind="change", details=same).status_code == 422
    assert alex.try_to("changes", active, kind="change").status_code == 422


def test_asking_for_the_same_change_twice_asks_once(sam, alex, active):
    pinned = NEW_DATE | {"pin": {"latitude": -37.8, "longitude": 144.9}}
    first = alex.does("changes", active, kind="change", details=pinned)

    assert alex.does("changes", active, kind="change", details=pinned) == first
    other = pinned | {"title": "Something else"}
    assert alex.try_to("changes", active, kind="change", details=other).status_code == 409


def test_a_late_quest_can_change_without_a_new_date(sam, alex, active, at):
    at.set("2026-12-25 09:00")
    details = {"title": "Get soy milk", "due_date": "2026-12-18"}

    asked = alex.does("changes", active, kind="change", details=details)

    assert asked["change"]["fields"] == ["title"]


# Places


def test_places_are_shared_and_can_be_renamed(sam, alex):
    body = {"name": "Supermarket", "latitude": -37.8, "longitude": 144.9}
    place = sam.http.post("/api/places", json=body).json()
    quest = alex.ask(place_id=place["id"])
    assert quest["place"]["name"] == "Supermarket"

    alex.http.patch(f"/api/places/{place['id']}", json={"name": "Greengrocer"})

    assert [saved["name"] for saved in sam.get("/places")] == ["Greengrocer"]
    assert sam.get(f"/quests/{quest['id']}")["place"]["name"] == "Greengrocer"


def test_a_one_off_pin_is_not_listed_until_it_is_named(sam):
    quest = sam.ask(pin={"latitude": -37.8, "longitude": 144.9})
    assert sam.get("/places") == []

    sam.http.patch(f"/api/places/{quest['place']['id']}", json={"name": "Park"})

    assert [place["name"] for place in sam.get("/places")] == ["Park"]


# Privacy


@pytest.fixture
def outsider(app, sam, alex, engine):
    """Someone from another household. The app allows only one, so it's made by hand."""
    from sqlmodel import Session

    from app.models import Household

    with Session(engine) as db:
        db.add(Household(name="Others", invite_code="OTHER-CODE"))
        db.commit()
    return Partner(app, "join", invite_code="OTHER-CODE", name="Kim", email="kim@example.com")


def test_other_households_see_nothing(sam, alex, outsider, active):
    asked = alex.does("changes", active, kind="change", details=NEW_DATE)
    place = sam.http.post("/api/places", json={"name": "Home", "latitude": 1, "longitude": 1})
    place_id = place.json()["id"]

    assert outsider.get("/quests") == []
    assert outsider.get("/places") == []
    assert outsider.get("/me")["partner"] is None
    refused = [
        outsider.http.get(f"/api/quests/{active['id']}"),
        outsider.try_to("done", asked),
        outsider.try_to("seen", asked),
        outsider.try_to_answer("agree", asked),
        outsider.http.patch(f"/api/places/{place_id}", json={"name": "Mine"}),
        outsider.http.post(
            "/api/quests",
            json={
                "request_id": str(uuid4()),
                "title": "Peek",
                "together": False,
                "place_id": place_id,
            },
        ),
    ]
    assert [response.status_code for response in refused] == [404] * len(refused)


@pytest.mark.parametrize("path", ["/quests", "/quests/1", "/places", "/leaderboard", "/me"])
def test_everything_needs_signing_in(app, path):
    from fastapi.testclient import TestClient

    assert TestClient(app).get(f"/api{path}").status_code == 401
