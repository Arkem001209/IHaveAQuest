from pathlib import PurePosixPath

from starlette.exceptions import HTTPException
from starlette.responses import Response
from starlette.staticfiles import StaticFiles
from starlette.types import Scope


class FrontendFiles(StaticFiles):
    """Serves the built Vue app, sending page addresses it doesn't know to index.html.

    Vue handles those pages in the browser. Unknown API paths and missing files
    such as scripts still return a 404.
    """

    async def get_response(self, path: str, scope: Scope) -> Response:
        try:
            response = await super().get_response(path, scope)
        except HTTPException as error:
            requested = PurePosixPath(path)
            is_page = requested.parts[:1] != ("api",) and not requested.suffix
            if error.status_code != 404 or not is_page:
                raise
            response = await super().get_response("index.html", scope)

        # Hashed assets never change. Everything else must be rechecked, or phones
        # could keep running an old version after a deploy.
        is_hashed = path.startswith("assets/") and response.status_code in (200, 304)
        response.headers["Cache-Control"] = (
            "public, max-age=31536000, immutable" if is_hashed else "no-cache"
        )
        return response
