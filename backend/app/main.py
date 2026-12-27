import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, FastAPI
from pydantic import BaseModel

from app import accounts, leaderboard, places, quests
from app.db import make_engine
from app.frontend import FrontendFiles
from app.settings import load_settings

DEFAULT_STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


class Health(BaseModel):
    status: str
    version: str


api = APIRouter(prefix="/api")


@api.get("/health")
def health() -> Health:
    # Render sets RENDER_GIT_COMMIT, so a deploy can check which version is answering.
    return Health(status="ok", version=os.environ.get("RENDER_GIT_COMMIT", "dev"))


for router in (accounts.router, quests.router, places.router, leaderboard.router):
    api.include_router(router)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # Stops the app here, with a clear message, if a setting is missing.
    app.state.settings = load_settings()
    app.state.engine = make_engine(app.state.settings.database_url)
    app.state.throttle = accounts.Throttle()
    yield
    app.state.engine.dispose()


def create_app(static_dir: Path = DEFAULT_STATIC_DIR) -> FastAPI:
    app = FastAPI(
        title="I Have a Quest",
        docs_url="/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )
    app.include_router(api)

    # In development the Vite server serves the frontend, so there is nothing to mount.
    if static_dir.is_dir():
        app.mount("/", FrontendFiles(directory=static_dir, html=True), name="frontend")

    return app


app = create_app()
