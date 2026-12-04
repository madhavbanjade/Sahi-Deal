# apps/api conventions

Repo-wide commands and rules are in the root `CLAUDE.md`.

## Folders (`src/sahi_deal/`)
- `config.py`: pydantic-settings. The only place that reads env vars.
- `api/`: FastAPI routers and Pydantic request/response schemas, one module per resource.
- `services/`: service classes holding the business logic (auth, deals, reviews).
- `db/`: SQLAlchemy 2.0 models, async session, repository classes. Migrations go in `apps/api/alembic/`.
- `scrapers/`: `BaseScraper` plus one adapter per store. Pure functions from HTML to `ScrapedProduct`; no DB access.
- `ingest/`: the adapter registry and the upsert/deactivate/`scrape_runs` logic.
- `main.py` is the API entry point; `worker.py` is the scraper loop, a separate process that never runs inside the API.
- Imports only go one way: `api → services → db` and `worker → ingest → (scrapers, db)`. Never the reverse.

## Data access
- Routers stay thin: parse the input, call a service, return a schema. No SQL in routers or services.
- Queries live in repositories, using async SQLAlchemy with asyncpg.
- One transaction per request. Derived columns such as `rating_avg` and `review_count` change in the same transaction.
- Deal listings always apply the deal predicate: active, discounted, and not stale (see `docs/architecture.md`).

## Error handling
- Services raise domain exceptions (not found, conflict, forbidden) and never import FastAPI.
- Exception handlers registered in `main.py` turn them into HTTP errors with a `{"detail": ...}` body.
  Don't raise `HTTPException` in services.
- A failing scraper must not stop the worker. Log the error, write a `scrape_runs` row with status `error`, and move to the next store.
- Log a warning when a run finds 0 items or fewer than 50% of the previous run.

## Auth
- Passwords are hashed with argon2. The session is a signed JWT (7-day expiry) in an httpOnly, SameSite=Lax cookie.
- Routes get the user from the `current_user` dependency, with a required and an optional variant.
  Ownership checks (for example, only the author can edit a review) go in the service.

## Tests (`apps/api/tests/`)
- Test files mirror the package (`tests/services/test_reviews.py`). Shared fixtures go in `conftest.py`.
- Tests that touch the database run against the real Postgres test DB (`TEST_DATABASE_URL`), with each
  test rolled back afterwards. Don't mock the database.
- Call endpoints through `httpx.AsyncClient`.
- Scraper tests parse saved HTML in `tests/fixtures/<store-slug>/` and never make live network calls.
