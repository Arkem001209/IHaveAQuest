"""Signing up, joining, signing in and staying signed in."""

import hashlib
import hmac
import secrets
import threading
from datetime import datetime, timedelta
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import AfterValidator, BaseModel, StringConstraints
from sqlalchemy import text
from sqlmodel import col, delete, select

from app import clock
from app.db import DbSession
from app.models import Household, SignInSession, User

COOKIE = "quest_session"
SESSION_LENGTH = timedelta(days=180)
SESSION_RENEW_AFTER = timedelta(days=1)
MIN_PASSWORD_LENGTH = 10

INVITE_WORDS = (
    "BADGER BISCUIT CASTLE COMPASS DRAGON FERRY GARDEN HARBOUR KOALA LANTERN MAGPIE MUFFIN "
    "PANCAKE PARROT PICNIC PIRATE POCKET PUZZLE ROCKET SADDLE TEAPOT TIMBER TUNNEL WOMBAT"
).split()
# Without 0, O, 1, I and L, which look alike.
INVITE_CHARACTERS = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"

# OWASP's smallest recommended Argon2id settings, because the free server has little memory.
hasher = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)
hashing_slots = threading.BoundedSemaphore(4)
# Checked when no account matches, so that a reply's speed doesn't reveal who has one.
UNKNOWN_USER_HASH = hasher.hash(secrets.token_urlsafe())


def hash_password(password: str) -> str:
    with hashing_slots:
        return hasher.hash(password)


def password_matches(password_hash: str, password: str) -> bool:
    try:
        with hashing_slots:
            return hasher.verify(password_hash, password)
    except VerificationError:
        return False


class Throttle:
    """Makes repeated wrong guesses wait, twice as long each time, up to a minute.

    Held in memory, because the app runs as a single process.
    """

    FREE_GUESSES = 5
    LONGEST_WAIT = 60
    FORGET_AFTER = timedelta(minutes=15)

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._guesses: dict[str, tuple[int, datetime]] = {}

    def check(self, key: str) -> None:
        with self._lock:
            count, last = self._guesses.get(key, (0, clock.now()))
        if count < self.FREE_GUESSES:
            return
        wait = min(2 ** (count - self.FREE_GUESSES + 1), self.LONGEST_WAIT)
        remaining = (last + timedelta(seconds=wait) - clock.now()).total_seconds()
        if remaining > 0:
            seconds = int(remaining) + 1
            raise HTTPException(
                429,
                f"Too many wrong tries. Wait {seconds} seconds, then try again.",
                headers={"Retry-After": str(seconds)},
            )

    def wrong(self, key: str) -> None:
        with self._lock:
            now = clock.now()
            self._guesses = {
                k: v for k, v in self._guesses.items() if now - v[1] < self.FORGET_AFTER
            }
            count, _ = self._guesses.get(key, (0, now))
            self._guesses[key] = (count + 1, now)

    def right(self, key: str) -> None:
        with self._lock:
            self._guesses.pop(key, None)


def _email(value: str) -> str:
    name, _, domain = value.partition("@")
    if not name or "." not in domain or "@" in domain or any(c.isspace() for c in value):
        raise ValueError("Enter a full email address")
    return value


Trimmed = StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
Email = Annotated[
    str,
    StringConstraints(strip_whitespace=True, to_lower=True, max_length=254),
    AfterValidator(_email),
]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)]
NewPassword = Annotated[str, StringConstraints(min_length=MIN_PASSWORD_LENGTH, max_length=200)]


class SignUp(BaseModel):
    setup_code: Annotated[str, Trimmed]
    name: Name
    email: Email
    password: NewPassword


class Join(BaseModel):
    invite_code: Annotated[str, Trimmed]
    name: Name
    email: Email
    password: NewPassword


class SignIn(BaseModel):
    email: Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, max_length=254)]
    password: Annotated[str, StringConstraints(max_length=200)]


class Member(BaseModel):
    id: int
    name: str
    # 1 is drawn in red and 2 in blue.
    seat: int


class Me(BaseModel):
    user: Member
    partner: Member | None
    invite_code: str | None
    time_zone: str


class SignUpState(BaseModel):
    needs_first_account: bool


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def set_cookie(request: Request, response: Response, token: str) -> None:
    response.set_cookie(
        COOKIE,
        token,
        max_age=int(SESSION_LENGTH.total_seconds()),
        httponly=True,
        samesite="lax",
        # Safari refuses secure cookies on http://localhost, which is only used in development.
        secure=request.url.hostname not in ("localhost", "127.0.0.1"),
    )


def start_session(db: DbSession, request: Request, response: Response, user: User) -> None:
    assert user.id is not None
    now = clock.now()
    db.exec(delete(SignInSession).where(col(SignInSession.expires_at) <= now))
    token = secrets.token_urlsafe(32)
    db.add(
        SignInSession(
            token_hash=token_hash(token), user_id=user.id, expires_at=now + SESSION_LENGTH
        )
    )
    set_cookie(request, response, token)


def current_user(request: Request, response: Response, db: DbSession) -> User:
    token = request.cookies.get(COOKIE)
    signed_in = db.get(SignInSession, token_hash(token)) if token else None
    if token is None or signed_in is None or signed_in.expires_at <= clock.now():
        raise HTTPException(401, "Sign in first.")
    user = db.get_one(User, signed_in.user_id)
    if signed_in.expires_at < clock.now() + SESSION_LENGTH - SESSION_RENEW_AFTER:
        signed_in.expires_at = clock.now() + SESSION_LENGTH
        db.add(signed_in)
        db.commit()
        set_cookie(request, response, token)
    return user


CurrentUser = Annotated[User, Depends(current_user)]


def member(user: User) -> Member:
    assert user.id is not None
    return Member(id=user.id, name=user.name, seat=user.seat)


def describe_me(db: DbSession, user: User) -> Me:
    household = db.get_one(Household, user.household_id)
    partner = db.exec(
        select(User).where(User.household_id == user.household_id, User.id != user.id)
    ).one_or_none()
    return Me(
        user=member(user),
        partner=member(partner) if partner else None,
        invite_code=household.invite_code,
        time_zone=household.time_zone,
    )


def new_invite_code() -> str:
    ending = "".join(secrets.choice(INVITE_CHARACTERS) for _ in range(4))
    return f"{secrets.choice(INVITE_WORDS)}-{ending}"


router = APIRouter()


@router.get("/auth/state")
def sign_up_state(db: DbSession) -> SignUpState:
    return SignUpState(needs_first_account=db.exec(select(User.id).limit(1)).first() is None)


@router.post("/auth/signup", status_code=201)
def sign_up(body: SignUp, request: Request, response: Response, db: DbSession) -> Me:
    throttle: Throttle = request.app.state.throttle
    throttle.check("setup")
    if not hmac.compare_digest(
        body.setup_code.encode(), request.app.state.settings.setup_code.encode()
    ):
        throttle.wrong("setup")
        raise HTTPException(403, "That setup code isn't right.")
    throttle.right("setup")

    # Two first sign-ups at once would otherwise both find no account.
    db.execute(text("SELECT pg_advisory_xact_lock(1)"))
    if db.exec(select(User.id).limit(1)).first() is not None:
        raise HTTPException(409, "The first account already exists. Join with an invite code.")

    household = Household(name=f"{body.name}'s map", invite_code=new_invite_code())
    db.add(household)
    db.flush()
    assert household.id is not None
    user = User(
        household_id=household.id,
        seat=1,
        name=body.name,
        email=body.email,
        password_hash=hash_password(body.password),
    )
    db.add(user)
    db.flush()
    start_session(db, request, response, user)
    db.commit()
    return describe_me(db, user)


@router.post("/auth/join", status_code=201)
def join(body: Join, request: Request, response: Response, db: DbSession) -> Me:
    throttle: Throttle = request.app.state.throttle
    throttle.check("join")
    household = db.exec(
        select(Household)
        .where(Household.invite_code == body.invite_code.upper().replace(" ", ""))
        .with_for_update()
    ).one_or_none()
    if household is None:
        throttle.wrong("join")
        raise HTTPException(403, "That invite code isn't right, or it has been used.")
    throttle.right("join")

    if db.exec(select(User.id).where(User.email == body.email)).first() is not None:
        raise HTTPException(409, "That email already has an account.")

    assert household.id is not None
    user = User(
        household_id=household.id,
        seat=2,
        name=body.name,
        email=body.email,
        password_hash=hash_password(body.password),
    )
    household.invite_code = None
    db.add_all([household, user])
    db.flush()
    start_session(db, request, response, user)
    db.commit()
    return describe_me(db, user)


@router.post("/auth/login")
def sign_in(body: SignIn, request: Request, response: Response, db: DbSession) -> Me:
    throttle: Throttle = request.app.state.throttle
    key = f"login:{body.email}"
    throttle.check(key)
    user = db.exec(select(User).where(User.email == body.email)).one_or_none()
    if not password_matches(user.password_hash if user else UNKNOWN_USER_HASH, body.password):
        throttle.wrong(key)
        raise HTTPException(401, "That email and password don't match.")
    assert user is not None
    throttle.right(key)
    start_session(db, request, response, user)
    db.commit()
    return describe_me(db, user)


@router.post("/auth/logout", status_code=204)
def sign_out(request: Request, response: Response, db: DbSession) -> None:
    if token := request.cookies.get(COOKIE):
        db.exec(delete(SignInSession).where(col(SignInSession.token_hash) == token_hash(token)))
        db.commit()
    response.delete_cookie(COOKIE)


@router.get("/me")
def me(user: CurrentUser, db: DbSession) -> Me:
    return describe_me(db, user)
