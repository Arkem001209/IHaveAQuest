import os
from dataclasses import dataclass, field

MIN_SETUP_CODE_LENGTH = 12


class MissingSetting(RuntimeError):
    pass


@dataclass(frozen=True)
class Settings:
    database_url: str = field(repr=False)
    setup_code: str = field(repr=False)


def database_url() -> str:
    """The database address, naming the driver this app uses."""
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        raise MissingSetting("DATABASE_URL is not set. It is the Postgres connection string.")
    scheme, separator, rest = url.partition("://")
    if not separator or scheme not in ("postgres", "postgresql", "postgresql+psycopg"):
        raise MissingSetting("DATABASE_URL must start with postgresql://")
    return f"postgresql+psycopg://{rest}"


def load_settings() -> Settings:
    url = database_url()
    setup_code = os.environ.get("SETUP_CODE", "").strip()
    if len(setup_code) < MIN_SETUP_CODE_LENGTH:
        raise MissingSetting(
            "SETUP_CODE is not set or is too short. It is the secret that creating the first "
            f"account asks for, and needs at least {MIN_SETUP_CODE_LENGTH} characters."
        )
    return Settings(database_url=url, setup_code=setup_code)
