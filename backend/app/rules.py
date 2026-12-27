"""Who can do what to a quest, and what a done quest is worth. No database here."""

from datetime import date, datetime, time, timedelta
from enum import StrEnum
from zoneinfo import ZoneInfo

from app.models import ChangeRequest, Quest, Status

ON_TIME_POINTS = 2
LATE_POINTS = 1


class Action(StrEnum):
    ASK = "ask"
    EDIT = "edit"
    CANCEL = "cancel"
    ACCEPT = "accept"
    DECLINE = "decline"
    HAND_BACK = "hand_back"
    DONE = "done"
    UNDO = "undo"
    HEART = "heart"
    ASK_AGAIN = "ask_again"
    ASK_CHANGE = "ask_change"
    ASK_CANCEL = "ask_cancel"
    AGREE_CHANGE = "agree_change"
    DECLINE_CHANGE = "decline_change"
    WITHDRAW_CHANGE = "withdraw_change"


class Waiting(StrEnum):
    """What a quest needs from the person looking at it."""

    ANSWER = "answer"
    CHANGE = "change"
    HEART = "heart"


def allowed_actions(
    quest: Quest, user_id: int, change: ChangeRequest | None, heart_senders: set[int]
) -> set[Action]:
    """The moves this partner can make now. `change` is the waiting change request, if any."""
    is_asker = quest.asker_id == user_id
    is_doer = quest.together or not is_asker

    if quest.status == Status.OPEN:
        return {Action.EDIT, Action.CANCEL} if is_asker else {Action.ACCEPT, Action.DECLINE}

    if quest.status == Status.ACTIVE:
        actions = set()
        if is_doer:
            actions.add(Action.DONE)
        if not is_asker:
            actions.add(Action.HAND_BACK)
        if change is None:
            actions.add(Action.ASK_CHANGE)
            if is_asker:
                actions.add(Action.ASK_CANCEL)
        elif change.asked_by_id == user_id:
            actions.add(Action.WITHDRAW_CHANGE)
        else:
            actions |= {Action.AGREE_CHANGE, Action.DECLINE_CHANGE}
        return actions

    actions = set()
    if quest.status == Status.DONE:
        if is_doer and not heart_senders:
            actions.add(Action.UNDO)
        if (is_asker or quest.together) and user_id not in heart_senders:
            actions.add(Action.HEART)
    if quest.status in (Status.DONE, Status.DECLINED) and is_asker:
        actions.add(Action.ASK_AGAIN)
    return actions


def waiting_for(actions: set[Action]) -> Waiting | None:
    if Action.ACCEPT in actions:
        return Waiting.ANSWER
    if Action.AGREE_CHANGE in actions:
        return Waiting.CHANGE
    if Action.HEART in actions:
        return Waiting.HEART
    return None


def deadline(due_date: date | None, due_time: time | None, zone: ZoneInfo) -> datetime | None:
    """The moment a quest becomes late: its due time, or midnight at the end of its due date."""
    if due_date is None:
        return None
    if due_time is not None:
        return datetime.combine(due_date, due_time, zone)
    return datetime.combine(due_date + timedelta(days=1), time(), zone)


def is_late(quest: Quest, at: datetime, zone: ZoneInfo) -> bool:
    due = deadline(quest.due_date, quest.due_time, zone)
    return due is not None and at >= due


def points(quest: Quest, done_at: datetime, zone: ZoneInfo) -> int:
    return LATE_POINTS if is_late(quest, done_at, zone) else ON_TIME_POINTS


def month_of(moment: datetime, zone: ZoneInfo) -> str:
    return moment.astimezone(zone).strftime("%Y-%m")
