# IHaveAQuest

task tracker with extra steps

An installable web app for sending each other quests. The frontend is Vue 3, the backend is FastAPI, and both ship as one container.

## Run it locally

You need [Node 24](https://nodejs.org) and [uv](https://docs.astral.sh/uv/). Use two terminals:

```sh
cd backend
uv run uvicorn app.main:app --reload
```

```sh
cd frontend
npm install
npm run dev
```

Then open http://localhost:5173. The API's own docs are at http://localhost:8000/api/docs.

## Run the checks

```sh
cd backend
uv run ruff check && uv run ruff format --check && uv run pytest
```

```sh
cd frontend
npm run lint && npm run format:check && npm run typecheck && npm test
```

The browser test runs against the real container:

```sh
docker build -t ihaveaquest .
docker run --rm -p 8000:8000 ihaveaquest
```

```sh
cd frontend
npx playwright install chromium
npm run test:e2e
```

GitHub Actions runs all of these on every pull request. See [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

## Secrets

This repository is public. Never commit passwords, keys or database addresses. Files named `.env` are ignored by git.
