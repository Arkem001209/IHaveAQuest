import calendar
from collections import defaultdict
from datetime import date

from fastapi import APIRouter
from pydantic import BaseModel
from sqlmodel import select

from app import clock, rules
from app.accounts import CurrentUser
from app.db import DbSession
from app.models import Quest, Status, User
from app.quests import household_zone


class Score(BaseModel):
    user_id: int
    points: int


class Month(BaseModel):
    # Such as 2026-12
    month: str
    scores: list[Score]
    # Nobody leads or wins a tied month.
    leader_id: int | None


class Leaderboard(BaseModel):
    this_month: Month
    last_day: date
    past_months: list[Month]
    lifetime: list[Score]


router = APIRouter()


@router.get("/leaderboard")
def leaderboard(user: CurrentUser, db: DbSession) -> Leaderboard:
    """Works out every score from the done quests. See docs/adr/0001."""
    zone = household_zone(db, user)
    members = db.exec(
        select(User.id).where(User.household_id == user.household_id).order_by(User.seat)
    ).all()
    done = db.exec(
        select(Quest).where(Quest.household_id == user.household_id, Quest.status == Status.DONE)
    )

    by_month: dict[str, dict[int, int]] = defaultdict(lambda: defaultdict(int))
    for quest in done:
        assert quest.done_at is not None
        points = rules.points(quest, quest.done_at, zone)
        for member in members:
            if quest.together or member != quest.asker_id:
                by_month[rules.month_of(quest.done_at, zone)][member] += points

    def scores(points: dict[int, int]) -> list[Score]:
        return [Score(user_id=member, points=points.get(member, 0)) for member in members]

    def month(name: str) -> Month:
        points = by_month.get(name, {})
        best = max(points.values(), default=0)
        leaders = [member for member in members if best and points.get(member, 0) == best]
        return Month(
            month=name,
            scores=scores(points),
            leader_id=leaders[0] if len(leaders) == 1 else None,
        )

    today = clock.now().astimezone(zone).date()
    this_month = today.strftime("%Y-%m")
    lifetime: dict[int, int] = defaultdict(int)
    for points in by_month.values():
        for member, amount in points.items():
            lifetime[member] += amount

    return Leaderboard(
        this_month=month(this_month),
        last_day=today.replace(day=calendar.monthrange(today.year, today.month)[1]),
        past_months=[month(name) for name in sorted(by_month, reverse=True) if name < this_month],
        lifetime=scores(lifetime),
    )
