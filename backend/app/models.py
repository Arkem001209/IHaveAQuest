from datetime import date, datetime, time
from enum import StrEnum
from typing import Any
from uuid import UUID

from sqlalchemy import CheckConstraint, Column, DateTime, Index, String, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, SQLModel

from app import clock


class Status(StrEnum):
    OPEN = "open"
    ACTIVE = "active"
    DECLINED = "declined"
    DONE = "done"
    CANCELLED = "cancelled"


class ChangeKind(StrEnum):
    CHANGE = "change"
    CANCEL = "cancel"


class Answer(StrEnum):
    AGREED = "agreed"
    DECLINED = "declined"
    WITHDRAWN = "withdrawn"
    # The quest was finished or handed back before anyone answered.
    CLOSED = "closed"


def one_of(column: str, values: type[StrEnum]) -> CheckConstraint:
    allowed = ", ".join(f"'{value}'" for value in values)
    return CheckConstraint(f"{column} IN ({allowed})", name=f"{column}_known")


def timestamp(**options: Any) -> Any:
    return Field(sa_type=DateTime(timezone=True), **options)  # type: ignore[call-overload]


class Household(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str
    # Cleared once the second person has joined, so a code works only once.
    invite_code: str | None = Field(default=None, unique=True)
    time_zone: str = "Australia/Melbourne"
    created_at: datetime = timestamp(default_factory=clock.now)


class User(SQLModel, table=True):
    __table_args__ = (
        # Two seats, so a household can never have a third member.
        UniqueConstraint("household_id", "seat"),
        CheckConstraint("seat IN (1, 2)", name="seat_known"),
    )

    id: int | None = Field(default=None, primary_key=True)
    household_id: int = Field(foreign_key="household.id")
    seat: int
    name: str
    email: str = Field(unique=True)
    password_hash: str
    created_at: datetime = timestamp(default_factory=clock.now)


class SignInSession(SQLModel, table=True):
    __tablename__ = "session"

    token_hash: str = Field(primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    expires_at: datetime = timestamp()


class Place(SQLModel, table=True):
    __table_args__ = (CheckConstraint("NOT saved OR name IS NOT NULL", name="saved_has_name"),)

    id: int | None = Field(default=None, primary_key=True)
    household_id: int = Field(foreign_key="household.id", index=True)
    name: str | None = None
    latitude: float
    longitude: float
    saved: bool = False


class Quest(SQLModel, table=True):
    __table_args__ = (
        one_of("status", Status),
        CheckConstraint("due_time IS NULL OR due_date IS NOT NULL", name="time_has_date"),
        CheckConstraint("(status = 'done') = (done_at IS NOT NULL)", name="done_has_time"),
        UniqueConstraint("asker_id", "request_id"),
    )

    id: int | None = Field(default=None, primary_key=True)
    household_id: int = Field(foreign_key="household.id", index=True)
    asker_id: int = Field(foreign_key="user.id")
    # Made up by the phone, so sending the same new quest twice creates one.
    request_id: UUID
    together: bool
    title: str
    note: str | None = None
    due_date: date | None = None
    due_time: time | None = None
    place_id: int | None = Field(default=None, foreign_key="place.id")
    status: str = Field(default=Status.OPEN, sa_type=String)
    seen_at: datetime | None = timestamp(default=None, nullable=True)
    done_at: datetime | None = timestamp(default=None, nullable=True)
    done_by_id: int | None = Field(default=None, foreign_key="user.id")
    version: int = 1
    created_at: datetime = timestamp(default_factory=clock.now)


class ChangeRequest(SQLModel, table=True):
    __tablename__ = "change_request"
    __table_args__ = (
        one_of("kind", ChangeKind),
        one_of("answer", Answer),
        Index(
            "one_waiting_change_per_quest",
            "quest_id",
            unique=True,
            postgresql_where=text("answer IS NULL"),
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    quest_id: int = Field(foreign_key="quest.id", index=True)
    asked_by_id: int = Field(foreign_key="user.id")
    kind: str = Field(sa_type=String)
    # Only the details that would change, by column name.
    details: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSONB, nullable=False))
    reason: str | None = None
    answer: str | None = Field(default=None, sa_type=String)
    created_at: datetime = timestamp(default_factory=clock.now)
    answered_at: datetime | None = timestamp(default=None, nullable=True)


class Heart(SQLModel, table=True):
    quest_id: int = Field(foreign_key="quest.id", primary_key=True)
    sender_id: int = Field(foreign_key="user.id", primary_key=True)
    created_at: datetime = timestamp(default_factory=clock.now)


class QuestEvent(SQLModel, table=True):
    __tablename__ = "quest_event"
    __table_args__ = (UniqueConstraint("quest_id", "version"),)

    id: int | None = Field(default=None, primary_key=True)
    quest_id: int = Field(foreign_key="quest.id")
    actor_id: int = Field(foreign_key="user.id")
    action: str
    reason: str | None = None
    # The quest's version after this event.
    version: int
    created_at: datetime = timestamp(default_factory=clock.now)
