"""Sets a new password for someone who forgot theirs.

Run it from backend/ with DATABASE_URL set: uv run python -m app.reset_password you@example.com
"""

import getpass
import sys

from sqlalchemy import Engine
from sqlmodel import Session, col, delete, select

from app.accounts import MIN_PASSWORD_LENGTH, hash_password
from app.db import make_engine
from app.models import SignInSession, User
from app.settings import MissingSetting, database_url


def reset_password(engine: Engine, email: str, password: str) -> str:
    """Changes the password, signs that person out everywhere and returns their name."""
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"Use at least {MIN_PASSWORD_LENGTH} characters.")
    with Session(engine) as db:
        user = db.exec(select(User).where(User.email == email.strip().lower())).one_or_none()
        if user is None:
            raise ValueError("No account has that email.")
        user.password_hash = hash_password(password)
        db.add(user)
        db.exec(delete(SignInSession).where(col(SignInSession.user_id) == user.id))
        db.commit()
        return user.name


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("Usage: uv run python -m app.reset_password you@example.com")
    try:
        engine = make_engine(database_url())
        password = getpass.getpass("New password: ")
        if password != getpass.getpass("Same again: "):
            sys.exit("Those two don't match. Nothing changed.")
        name = reset_password(engine, sys.argv[1], password)
    except (MissingSetting, ValueError) as error:
        sys.exit(str(error))
    print(f"{name} has a new password and is signed out everywhere.")


if __name__ == "__main__":
    main()
