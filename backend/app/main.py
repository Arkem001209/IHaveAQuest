import os
from pathlib import Path

from fastapi import APIRouter, FastAPI
from pydantic import BaseModel

from app.frontend import FrontendFiles

DEFAULT_STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


class Health(BaseModel):
    status: str
    version: str


api = APIRouter(prefix="/api")


@api.get("/health")
def health() -> Health:
    # Render sets RENDER_GIT_COMMIT, so a deploy can check which version is answering.
    return Health(status="ok", version=os.environ.get("RENDER_GIT_COMMIT", "dev"))


def create_app(static_dir: Path = DEFAULT_STATIC_DIR) -> FastAPI:
    app = FastAPI(
        title="I Have a Quest",
        docs_url="/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
    )
    app.include_router(api)

    # In development the Vite server serves the frontend, so there is nothing to mount.
    if static_dir.is_dir():
        app.mount("/", FrontendFiles(directory=static_dir, html=True), name="frontend")

    return app


app = create_app()
