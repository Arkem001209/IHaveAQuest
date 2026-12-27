"""Every allowed and refused move, for both partners in every state."""

from uuid import uuid4

import pytest

from app.models import ChangeRequest, Quest
from app.rules import Action, allowed_actions

ASKER, OTHER = 1, 2
A = Action


def quest(status, together=False):
    return Quest(
        id=1,
        household_id=1,
        asker_id=ASKER,
        request_id=uuid4(),
        together=together,
        title="Quest",
        status=status,
    )


def change(asked_by):
    return ChangeRequest(id=1, quest_id=1, asked_by_id=asked_by, kind="change")


@pytest.mark.parametrize(
    ("status", "together", "change_by", "hearts", "asker_can", "other_can"),
    [
        ("open", False, None, set(), {A.EDIT, A.CANCEL}, {A.ACCEPT, A.DECLINE}),
        ("open", True, None, set(), {A.EDIT, A.CANCEL}, {A.ACCEPT, A.DECLINE}),
        (
            "active",
            False,
            None,
            set(),
            {A.ASK_CHANGE, A.ASK_CANCEL},
            {A.DONE, A.HAND_BACK, A.ASK_CHANGE},
        ),
        (
            "active",
            True,
            None,
            set(),
            {A.DONE, A.ASK_CHANGE, A.ASK_CANCEL},
            {A.DONE, A.HAND_BACK, A.ASK_CHANGE},
        ),
        (
            "active",
            False,
            ASKER,
            set(),
            {A.WITHDRAW_CHANGE},
            {A.DONE, A.HAND_BACK, A.AGREE_CHANGE, A.DECLINE_CHANGE},
        ),
        (
            "active",
            False,
            OTHER,
            set(),
            {A.AGREE_CHANGE, A.DECLINE_CHANGE},
            {A.DONE, A.HAND_BACK, A.WITHDRAW_CHANGE},
        ),
        ("done", False, None, set(), {A.HEART, A.ASK_AGAIN}, {A.UNDO}),
        ("done", False, None, {ASKER}, {A.ASK_AGAIN}, set()),
        ("done", True, None, set(), {A.HEART, A.UNDO, A.ASK_AGAIN}, {A.HEART, A.UNDO}),
        ("done", True, None, {OTHER}, {A.HEART, A.ASK_AGAIN}, set()),
        ("done", True, None, {ASKER, OTHER}, {A.ASK_AGAIN}, set()),
        ("declined", False, None, set(), {A.ASK_AGAIN}, set()),
        ("declined", True, None, set(), {A.ASK_AGAIN}, set()),
        ("cancelled", False, None, set(), set(), set()),
        ("cancelled", True, None, set(), set(), set()),
    ],
)
def test_moves(status, together, change_by, hearts, asker_can, other_can):
    waiting = change(change_by) if change_by else None

    assert allowed_actions(quest(status, together), ASKER, waiting, hearts) == asker_can
    assert allowed_actions(quest(status, together), OTHER, waiting, hearts) == other_can
