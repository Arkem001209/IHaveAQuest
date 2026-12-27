import pytest


@pytest.fixture
def finish(sam, alex, at):
    """Has Alex finish a quest at a given Melbourne time."""

    def finish(when, asker=None, together=False, **due):
        asker = asker or sam
        doer = alex if asker is sam else sam
        quest = doer.does("accept", asker.ask(together=together, **due))
        at.set(when)
        return doer.does("done", quest)

    return finish


@pytest.mark.parametrize(
    ("due", "done", "points"),
    [
        ({}, "2026-12-31 23:00", 2),
        ({"due_date": "2026-12-15"}, "2026-12-15 23:59:59", 2),
        ({"due_date": "2026-12-15"}, "2026-12-16 00:00", 1),
        ({"due_date": "2026-12-16", "due_time": "17:00"}, "2026-12-16 16:59:59", 2),
        ({"due_date": "2026-12-16", "due_time": "17:00"}, "2026-12-16 17:00:01", 1),
    ],
)
def test_on_time_is_worth_two_and_late_is_worth_one(sam, alex, finish, due, done, points):
    assert finish(done, **due)["points"] == points
    assert sam.scores() == {sam.id: 0, alex.id: points}


@pytest.mark.parametrize(
    ("due_date", "on_time", "late"),
    [
        # Clocks go back at 3 am on 4 April 2027, so this day lasts 25 hours.
        ("2027-04-04", "2027-04-04 23:59:59", "2027-04-05 00:00"),
        # They go forward at 2 am on 4 October 2026, so this one lasts 23.
        ("2026-10-04", "2026-10-04 23:59:59", "2026-10-05 00:00"),
    ],
)
def test_midnight_is_right_when_daylight_saving_changes(finish, at, due_date, on_time, late):
    at.set(f"{due_date} 00:30")
    assert finish(on_time, due_date=due_date)["points"] == 2

    at.set(f"{due_date} 00:30")
    assert finish(late, due_date=due_date)["points"] == 1


def test_an_agreed_later_date_counts_as_on_time(sam, alex, at):
    quest = alex.does("accept", sam.ask("Quest", due_date="2026-12-15"))
    details = {"title": "Quest", "due_date": "2026-12-17"}
    quest = sam.answers("agree", alex.does("changes", quest, kind="change", details=details))
    at.set("2026-12-17 20:00")

    assert alex.does("done", quest)["points"] == 2


def test_together_quests_score_for_both(sam, alex, finish):
    finish("2026-12-15 13:00", together=True)

    board = sam.get("/leaderboard")

    assert sam.scores() == {sam.id: 2, alex.id: 2}
    assert board["this_month"]["leader_id"] is None


def test_months_change_at_midnight_in_melbourne(sam, alex, finish, at):
    finish("2026-12-31 23:59:59")
    assert sam.get("/leaderboard")["last_day"] == "2026-12-31"

    at.set("2027-01-01 00:00")
    board = sam.get("/leaderboard")
    assert (board["this_month"]["month"], board["last_day"]) == ("2027-01", "2027-01-31")
    assert sam.scores() == {sam.id: 0, alex.id: 0}
    assert board["past_months"] == [
        {
            "month": "2026-12",
            "leader_id": alex.id,
            "scores": [{"user_id": sam.id, "points": 0}, {"user_id": alex.id, "points": 2}],
        }
    ]
    assert board["lifetime"][1] == {"user_id": alex.id, "points": 2}


def test_a_tied_month_has_no_winner(sam, alex, finish, at):
    finish("2026-12-15 13:00")
    finish("2026-12-15 14:00", asker=alex)
    at.set("2027-02-01 09:00")

    assert sam.get("/leaderboard")["past_months"][0]["leader_id"] is None


def test_undo_takes_the_points_back_even_after_the_month_ends(sam, alex, finish, at):
    quest = finish("2026-12-31 20:00")
    at.set("2027-01-02 09:00")
    assert len(sam.get("/leaderboard")["past_months"]) == 1

    alex.does("undo", quest)

    board = sam.get("/leaderboard")
    assert board["past_months"] == []
    assert [score["points"] for score in board["lifetime"]] == [0, 0]
