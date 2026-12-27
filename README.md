# IHaveAQuest

task tracker with extra steps

An installable web app for sending each other quests. The frontend is Vue 3, the backend is FastAPI, and both ship as one container.

## Run it locally

You need [Node 24](https://nodejs.org), [uv](https://docs.astral.sh/uv/) and [Docker](https://docs.docker.com/get-started/get-docker/). Start a database once, with a second one for the tests:

```sh
docker run -d --name quest-db -p 5432:5432 -e POSTGRES_HOST_AUTH_METHOD=trust postgres:18
docker exec quest-db createdb -U postgres quest_test
```

Then use two terminals. The setup code is what the first person types to create their account:

```sh
cd backend
export DATABASE_URL=postgresql://postgres@localhost/postgres
export SETUP_CODE=a-setup-code-for-tests
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

```sh
cd frontend
npm install
npm run dev
```

Then open http://localhost:5173. The API's own docs are at http://localhost:8000/api/docs.

Someone forgot their password? With `DATABASE_URL` set to the app's database, run `uv run python -m app.reset_password you@example.com` in `backend`.

## Run the checks

```sh
cd backend
export TEST_DATABASE_URL=postgresql://postgres@localhost/quest_test
uv run ruff check && uv run ruff format --check && uv run pytest
```

```sh
cd frontend
npm run lint && npm run format:check && npm run typecheck && npm test
```

The browser test runs against the real container and creates two accounts, so point it at a database with none:

```sh
docker build -t ihaveaquest .
docker run --rm -p 8000:8000 --add-host host.docker.internal:host-gateway \
  -e DATABASE_URL=postgresql://postgres@host.docker.internal/postgres \
  -e SETUP_CODE=a-setup-code-for-tests ihaveaquest
```

```sh
cd frontend
npx playwright install chromium
npm run test:e2e
```
