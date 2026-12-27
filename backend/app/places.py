from typing import Annotated

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, StringConstraints
from sqlmodel import col, select

from app.accounts import CurrentUser
from app.db import DbSession
from app.models import Place

PlaceName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]


class Pin(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class NewPlace(Pin):
    name: PlaceName


class Rename(BaseModel):
    name: PlaceName


class PlaceOut(Pin):
    id: int
    name: str | None
    saved: bool


def describe_place(place: Place) -> PlaceOut:
    return PlaceOut.model_validate(place, from_attributes=True)


router = APIRouter(prefix="/places")


@router.get("")
def list_places(user: CurrentUser, db: DbSession) -> list[PlaceOut]:
    places = db.exec(
        select(Place)
        .where(Place.household_id == user.household_id, col(Place.saved))
        .order_by(col(Place.name), col(Place.id))
    )
    return [describe_place(place) for place in places]


@router.post("", status_code=201)
def save_place(body: NewPlace, user: CurrentUser, db: DbSession) -> PlaceOut:
    place = Place(household_id=user.household_id, saved=True, **body.model_dump())
    db.add(place)
    db.commit()
    return describe_place(place)


@router.patch("/{place_id}")
def rename_place(place_id: int, body: Rename, user: CurrentUser, db: DbSession) -> PlaceOut:
    place = db.get(Place, place_id)
    if place is None or place.household_id != user.household_id:
        raise HTTPException(404, "There's no such place.")
    # Naming a pin that was used once also saves it for reuse.
    place.name = body.name
    place.saved = True
    db.add(place)
    db.commit()
    return describe_place(place)
