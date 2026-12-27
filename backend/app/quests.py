from collections.abc import Sequence
from datetime import date, datetime, time
from typing import Annotated, Any
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException
from fastapi.encoders import jsonable_encoder
from pydantic import AfterValidator, BaseModel, StringConstraints, model_validator
from sqlmodel import col, select

from app import clock, rules
from app.accounts import CurrentUser
from app.db import DbSession
from app.models import (
    Answer,
    ChangeKind,
    ChangeRequest,
    Heart,
    Household,
    Place,
    Quest,
    QuestEvent,
    Status,
    User,
)
from app.places import Pin, PlaceOut, describe_place
from app.rules import Action, Waiting

# What people send

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
OptionalText = Annotated[
    str | None,
    StringConstraints(strip_whitespace=True, max_length=500),
    AfterValidator(lambda value: value or None),
]


def _local_time(value: time | None) -> time | None:
    if value is not None and value.tzinfo is not None:
        raise ValueError("Give the time without a time zone")
    return value


class Details(BaseModel):
    title: Title
    note: OptionalText = None
    due_date: date | None = None
    due_time: Annotated[time | None, AfterValidator(_local_time)] = None
    # Either a saved place or a new pin.
    place_id: int | None = None
    pin: Pin | None = None

    @model_validator(mode="after")
    def check_parts(self) -> "Details":
        if self.due_time is not None and self.due_date is None:
            raise ValueError("A due time needs a due date")
        if self.place_id is not None and self.pin is not None:
            raise ValueError("Choose a saved place or a pin, not both")
        return self


class NewQuest(Details):
    request_id: UUID
    together: bool


class Move(BaseModel):
    """The version of the quest that the phone was showing."""

    version: int


class MoveWithReason(Move):
    reason: OptionalText = None


class EditedQuest(Details, Move):
    together: bool


class NewChange(Move):
    kind: ChangeKind
    details: Details | None = None
    reason: OptionalText = None

    @model_validator(mode="after")
    def check_kind(self) -> "NewChange":
        if (self.kind == ChangeKind.CHANGE) != (self.details is not None):
            raise ValueError("A change needs new details, and a cancellation has none")
        return self


# What people see


class ChangeOut(BaseModel):
    id: int
    asked_by_id: int
    kind: ChangeKind
    reason: str | None
    # Which details would change, and all the details as they would become.
    fields: list[str]
    title: str
    note: str | None
    due_date: date | None
    due_time: time | None
    place: PlaceOut | None


class QuestOut(BaseModel):
    id: int
    version: int
    asker_id: int
    together: bool
    title: str
    note: str | None
    due_date: date | None
    due_time: time | None
    place: PlaceOut | None
    status: Status
    seen: bool
    late: bool
    # What it scored, or for a quest that isn't done, what it would score now.
    points: int
    created_at: datetime
    done_at: datetime | None
    done_by_id: int | None
    heart_sender_ids: list[int]
    change: ChangeOut | None
    actions: list[Action]
    waiting: Waiting | None


class EventOut(BaseModel):
    actor_id: int
    action: Action
    reason: str | None
    created_at: datetime


class QuestWithHistory(QuestOut):
    history: list[EventOut]


def household_zone(db: DbSession, user: User) -> ZoneInfo:
    return ZoneInfo(db.get_one(Household, user.household_id).time_zone)


def describe_quests(db: DbSession, user: User, quests: Sequence[Quest]) -> list[QuestOut]:
    assert user.id is not None
    zone = household_zone(db, user)
    now = clock.now()
    ids = [quest.id for quest in quests]

    changes = {
        change.quest_id: change
        for change in db.exec(
            select(ChangeRequest).where(
                col(ChangeRequest.quest_id).in_(ids), col(ChangeRequest.answer).is_(None)
            )
        )
    }
    hearts: dict[int, list[int]] = {}
    for heart in db.exec(
        select(Heart).where(col(Heart.quest_id).in_(ids)).order_by(col(Heart.created_at))
    ):
        hearts.setdefault(heart.quest_id, []).append(heart.sender_id)
    place_ids = {quest.place_id for quest in quests}
    place_ids |= {change.details.get("place_id") for change in changes.values()}
    places = {
        place.id: describe_place(place)
        for place in db.exec(select(Place).where(col(Place.id).in_(place_ids - {None})))
    }

    def describe(quest: Quest) -> QuestOut:
        assert quest.id is not None and user.id is not None
        change = changes.get(quest.id)
        senders = hearts.get(quest.id, [])
        actions = rules.allowed_actions(quest, user.id, change, set(senders))
        current = current_details(quest)

        def details(values: dict[str, Any]) -> dict[str, Any]:
            shown = dict(values)
            shown["place"] = places.get(shown.pop("place_id"))
            return shown

        change_out = None
        if change is not None:
            assert change.id is not None
            change_out = ChangeOut(
                id=change.id,
                asked_by_id=change.asked_by_id,
                kind=ChangeKind(change.kind),
                reason=change.reason,
                fields=["place" if name == "place_id" else name for name in change.details],
                **details(current | change.details),
            )
        return QuestOut(
            id=quest.id,
            version=quest.version,
            asker_id=quest.asker_id,
            together=quest.together,
            status=Status(quest.status),
            seen=quest.seen_at is not None,
            late=quest.status in (Status.OPEN, Status.ACTIVE) and rules.is_late(quest, now, zone),
            points=rules.points(quest, quest.done_at or now, zone),
            created_at=quest.created_at,
            done_at=quest.done_at,
            done_by_id=quest.done_by_id,
            heart_sender_ids=senders,
            change=change_out,
            actions=sorted(actions),
            waiting=rules.waiting_for(actions),
            **details(current),
        )

    return [describe(quest) for quest in quests]


def describe_quest(db: DbSession, user: User, quest: Quest) -> QuestWithHistory:
    events = db.exec(
        select(QuestEvent).where(QuestEvent.quest_id == quest.id).order_by(col(QuestEvent.version))
    )
    return QuestWithHistory(
        **describe_quests(db, user, [quest])[0].model_dump(),
        history=[EventOut.model_validate(event, from_attributes=True) for event in events],
    )


# How quests change


def find_quest(db: DbSession, user: User, quest_id: int, *, lock: bool = False) -> Quest:
    query = select(Quest).where(Quest.id == quest_id, Quest.household_id == user.household_id)
    quest = db.exec(query.with_for_update() if lock else query).one_or_none()
    if quest is None:
        raise HTTPException(404, "There's no such quest.")
    return quest


def find_place_id(db: DbSession, user: User, body: Details) -> int | None:
    if body.pin is not None:
        place = Place(household_id=user.household_id, **body.pin.model_dump())
        db.add(place)
        db.flush()
        return place.id
    if body.place_id is not None:
        place = db.get(Place, body.place_id)
        if place is None or place.household_id != user.household_id:
            raise HTTPException(404, "There's no such place.")
    return body.place_id


def check_due(db: DbSession, user: User, body: Details, before: Quest | None = None) -> None:
    if before and (body.due_date, body.due_time) == (before.due_date, before.due_time):
        return
    due = rules.deadline(body.due_date, body.due_time, household_zone(db, user))
    if due is not None and due <= clock.now():
        raise HTTPException(422, "That due date has already passed.")


DETAIL_COLUMNS = ("title", "note", "due_date", "due_time", "place_id")


def current_details(quest: Quest) -> dict[str, Any]:
    return {name: getattr(quest, name) for name in DETAIL_COLUMNS}


def differing(db: DbSession, body: Details, details: dict[str, Any]) -> list[str]:
    """The names of the details that the phone sent and that aren't already so."""
    names = [
        name
        for name in ("title", "note", "due_date", "due_time")
        if jsonable_encoder(getattr(body, name)) != jsonable_encoder(details[name])
    ]
    if body.pin is None:
        same_place = body.place_id == details["place_id"]
    else:
        place = db.get(Place, details["place_id"]) if details["place_id"] else None
        same_place = place is not None and (place.latitude, place.longitude) == (
            body.pin.latitude,
            body.pin.longitude,
        )
    return names if same_place else [*names, "place_id"]


class Turn:
    """One partner's move on one quest, which stays locked until the move is saved."""

    def __init__(self, db: DbSession, user: User, quest: Quest, version: int, action: Action):
        assert user.id is not None and quest.id is not None
        self.db, self.user, self.quest, self.action = db, user, quest, action
        self.user_id: int = user.id
        self.change = db.exec(
            select(ChangeRequest).where(
                ChangeRequest.quest_id == quest.id, col(ChangeRequest.answer).is_(None)
            )
        ).one_or_none()
        # Whether this move already worked, such as on a double tap. Then there's nothing to do.
        self.repeated = False

        if quest.version != version:
            last = db.exec(
                select(QuestEvent).where(
                    QuestEvent.quest_id == quest.id, QuestEvent.version == quest.version
                )
            ).one()
            same_move = (last.actor_id, last.action) == (self.user_id, action)
            self.repeated = same_move and quest.version == version + 1
            if not self.repeated:
                raise self.out_of_date()
            return

        senders = db.exec(select(Heart.sender_id).where(Heart.quest_id == quest.id)).all()
        if action not in rules.allowed_actions(quest, self.user_id, self.change, set(senders)):
            raise self.refusal("That can't be done to this quest now.")

    def refusal(self, message: str) -> HTTPException:
        latest = jsonable_encoder(describe_quest(self.db, self.user, self.quest))
        return HTTPException(409, {"message": message, "quest": latest})

    def out_of_date(self) -> HTTPException:
        return self.refusal("This quest has changed. Here's the latest.")

    def result(self) -> QuestWithHistory:
        return describe_quest(self.db, self.user, self.quest)

    def answer_change(self, answer: Answer) -> None:
        if self.change is not None:
            self.change.answer = answer
            self.change.answered_at = clock.now()
            self.db.add(self.change)

    def save(self, reason: str | None = None) -> QuestWithHistory:
        assert self.quest.id is not None
        self.quest.version += 1
        self.db.add(self.quest)
        self.db.add(
            QuestEvent(
                quest_id=self.quest.id,
                actor_id=self.user_id,
                action=self.action,
                reason=reason,
                version=self.quest.version,
            )
        )
        self.db.commit()
        return self.result()


router = APIRouter()


@router.get("/quests")
def list_quests(user: CurrentUser, db: DbSession) -> list[QuestOut]:
    quests = db.exec(
        select(Quest)
        .where(Quest.household_id == user.household_id)
        .order_by(col(Quest.due_date).nulls_last(), col(Quest.due_time).nulls_last(), col(Quest.id))
    ).all()
    return describe_quests(db, user, quests)


@router.get("/quests/{quest_id}")
def get_quest(quest_id: int, user: CurrentUser, db: DbSession) -> QuestWithHistory:
    return describe_quest(db, user, find_quest(db, user, quest_id))


@router.post("/quests", status_code=201)
def ask_for_quest(body: NewQuest, user: CurrentUser, db: DbSession) -> QuestWithHistory:
    assert user.id is not None
    # Locking the asker makes a double tap wait for the first one, then find its quest.
    db.exec(select(User).where(User.id == user.id).with_for_update()).one()
    existing = db.exec(
        select(Quest).where(Quest.asker_id == user.id, Quest.request_id == body.request_id)
    ).one_or_none()
    if existing is not None:
        return describe_quest(db, user, existing)

    check_due(db, user, body)
    quest = Quest(
        household_id=user.household_id,
        asker_id=user.id,
        request_id=body.request_id,
        together=body.together,
        title=body.title,
        note=body.note,
        due_date=body.due_date,
        due_time=body.due_time,
        place_id=find_place_id(db, user, body),
    )
    db.add(quest)
    db.flush()
    assert quest.id is not None
    db.add(QuestEvent(quest_id=quest.id, actor_id=user.id, action=Action.ASK, version=1))
    db.commit()
    return describe_quest(db, user, quest)


@router.patch("/quests/{quest_id}")
def edit_quest(
    quest_id: int, body: EditedQuest, user: CurrentUser, db: DbSession
) -> QuestWithHistory:
    quest = find_quest(db, user, quest_id, lock=True)
    turn = Turn(db, user, quest, body.version, Action.EDIT)
    changed = differing(db, body, current_details(quest))
    if turn.repeated:
        if changed or body.together != quest.together:
            raise turn.out_of_date()
        return turn.result()
    check_due(db, user, body, before=quest)
    quest.together = body.together
    quest.title = body.title
    quest.note = body.note
    quest.due_date = body.due_date
    quest.due_time = body.due_time
    if "place_id" in changed:
        quest.place_id = find_place_id(db, user, body)
    return turn.save()


def finish_as(
    status: Status, action: Action, quest_id: int, body: MoveWithReason, user: User, db: DbSession
) -> QuestWithHistory:
    """Moves a quest to a new status. Any change request still waiting has no use then."""
    quest = find_quest(db, user, quest_id, lock=True)
    turn = Turn(db, user, quest, body.version, action)
    if turn.repeated:
        return turn.result()
    quest.status = status
    quest.done_at = clock.now() if status == Status.DONE else None
    quest.done_by_id = user.id if status == Status.DONE else None
    turn.answer_change(Answer.CLOSED)
    return turn.save(body.reason)


@router.post("/quests/{quest_id}/accept")
def accept(quest_id: int, body: Move, user: CurrentUser, db: DbSession) -> QuestWithHistory:
    move = MoveWithReason(version=body.version)
    return finish_as(Status.ACTIVE, Action.ACCEPT, quest_id, move, user, db)


@router.post("/quests/{quest_id}/decline")
def decline(
    quest_id: int, body: MoveWithReason, user: CurrentUser, db: DbSession
) -> QuestWithHistory:
    return finish_as(Status.DECLINED, Action.DECLINE, quest_id, body, user, db)


@router.post("/quests/{quest_id}/hand-back")
def hand_back(
    quest_id: int, body: MoveWithReason, user: CurrentUser, db: DbSession
) -> QuestWithHistory:
    return finish_as(Status.DECLINED, Action.HAND_BACK, quest_id, body, user, db)


@router.post("/quests/{quest_id}/cancel")
def cancel(quest_id: int, body: Move, user: CurrentUser, db: DbSession) -> QuestWithHistory:
    move = MoveWithReason(version=body.version)
    return finish_as(Status.CANCELLED, Action.CANCEL, quest_id, move, user, db)


@router.post("/quests/{quest_id}/done")
def mark_done(quest_id: int, body: Move, user: CurrentUser, db: DbSession) -> QuestWithHistory:
    move = MoveWithReason(version=body.version)
    return finish_as(Status.DONE, Action.DONE, quest_id, move, user, db)


@router.post("/quests/{quest_id}/undo")
def undo(quest_id: int, body: Move, user: CurrentUser, db: DbSession) -> QuestWithHistory:
    move = MoveWithReason(version=body.version)
    return finish_as(Status.ACTIVE, Action.UNDO, quest_id, move, user, db)


@router.post("/quests/{quest_id}/heart")
def send_heart(quest_id: int, body: Move, user: CurrentUser, db: DbSession) -> QuestWithHistory:
    quest = find_quest(db, user, quest_id, lock=True)
    turn = Turn(db, user, quest, body.version, Action.HEART)
    if turn.repeated:
        return turn.result()
    db.add(Heart(quest_id=quest_id, sender_id=turn.user_id))
    return turn.save()


@router.post("/quests/{quest_id}/seen")
def mark_seen(quest_id: int, user: CurrentUser, db: DbSession) -> QuestWithHistory:
    # Opening a quest changes nothing that anyone agrees to, so the version stays the same.
    quest = find_quest(db, user, quest_id, lock=True)
    if quest.asker_id != user.id and quest.seen_at is None:
        quest.seen_at = clock.now()
        db.add(quest)
        db.commit()
    return describe_quest(db, user, quest)


@router.post("/quests/{quest_id}/changes", status_code=201)
def ask_for_change(
    quest_id: int, body: NewChange, user: CurrentUser, db: DbSession
) -> QuestWithHistory:
    action = Action.ASK_CANCEL if body.kind == ChangeKind.CANCEL else Action.ASK_CHANGE
    quest = find_quest(db, user, quest_id, lock=True)
    turn = Turn(db, user, quest, body.version, action)
    if turn.repeated:
        asked = current_details(quest) | (turn.change.details if turn.change else {})
        if body.details is not None and differing(db, body.details, asked):
            raise turn.out_of_date()
        return turn.result()
    details: dict[str, Any] = {}
    if body.details is not None:
        check_due(db, user, body.details, before=quest)
        changed = differing(db, body.details, current_details(quest))
        if not changed:
            raise HTTPException(422, "Nothing is different yet.")
        details = {name: jsonable_encoder(getattr(body.details, name)) for name in changed}
        if "place_id" in details:
            details["place_id"] = find_place_id(db, user, body.details)
    db.add(
        ChangeRequest(
            quest_id=quest_id,
            asked_by_id=turn.user_id,
            kind=body.kind,
            details=details,
            reason=body.reason,
        )
    )
    return turn.save(body.reason)


def answer_change(
    change_id: int, version: int, action: Action, answer: Answer, user: User, db: DbSession
) -> QuestWithHistory:
    change = db.get(ChangeRequest, change_id)
    if change is None:
        raise HTTPException(404, "There's no such change.")
    quest = find_quest(db, user, change.quest_id, lock=True)
    turn = Turn(db, user, quest, version, action)
    if turn.repeated:
        return turn.result()
    if turn.change is None or turn.change.id != change_id:
        raise turn.refusal("That change has already been answered.")

    if answer == Answer.AGREED and turn.change.kind == ChangeKind.CANCEL:
        quest.status = Status.CANCELLED
    elif answer == Answer.AGREED:
        # Validating turns the stored dates back from text.
        agreed = Quest.model_validate(quest.model_dump() | turn.change.details)
        for name in turn.change.details:
            setattr(quest, name, getattr(agreed, name))
    turn.answer_change(answer)
    return turn.save()


@router.post("/changes/{change_id}/agree")
def agree_change(change_id: int, body: Move, user: CurrentUser, db: DbSession) -> QuestWithHistory:
    return answer_change(change_id, body.version, Action.AGREE_CHANGE, Answer.AGREED, user, db)


@router.post("/changes/{change_id}/decline")
def decline_change(
    change_id: int, body: Move, user: CurrentUser, db: DbSession
) -> QuestWithHistory:
    return answer_change(change_id, body.version, Action.DECLINE_CHANGE, Answer.DECLINED, user, db)


@router.post("/changes/{change_id}/withdraw")
def withdraw_change(
    change_id: int, body: Move, user: CurrentUser, db: DbSession
) -> QuestWithHistory:
    return answer_change(
        change_id, body.version, Action.WITHDRAW_CHANGE, Answer.WITHDRAWN, user, db
    )
