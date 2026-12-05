# Sahi Deal

Finds the cheapest current offers on clothing, food and electronics from Kathmandu Valley stores.
Next.js web app plus a FastAPI API that scrapes store websites into Postgres.

Design: [docs/architecture.md](docs/architecture.md) · Plan and current phase: [docs/roadmap.md](docs/roadmap.md)

## Layout

- `apps/web`: Next.js 16 (App Router, TS strict, Tailwind), npm workspace `@sahi-deal/web`
- `apps/api`: FastAPI, Python 3.12, uv project, package `sahi_deal` under `src/`
- `infra/postgres`: init SQL for the Postgres container (`docker-compose.yml` at the root)
- `docs/`: architecture and roadmap

## Commands (run from the repo root)

```sh
npm install && uv sync --directory apps/api   # setup
npm run db:up                                 # Postgres 16 on :5432 (dev + test DBs)
npm run dev                                   # web :3000 + api :8000 together
npm run dev:web                               # one app only (or dev:api)
npm run typecheck                             # both apps; typecheck:web / typecheck:api for one
npm run lint                                  # same pattern: lint:web, lint:api
npm run test                                  # pytest (api)
npm run test:e2e                              # Playwright (web); first: npx playwright install chromium (in apps/web)
npm run format                                # auto-format both apps
npm run <script> -w @sahi-deal/web            # any script of the web package
uv run --directory apps/api python -m pytest tests/test_health.py            # one test file
uv run --directory apps/api python -m pytest tests/test_health.py::test_name # one test
uv add --directory apps/api <pkg>             # api dependency (--dev for dev-only)
npm install <pkg> -w @sahi-deal/web           # web dependency
```

```sh
npm run migrate                               # alembic upgrade head (dev DB)
npm run migrate:new -- "add foo"              # autogenerate a revision, then review it by hand
npm run seed                                  # categories + placeholder store (safe to re-run)
```

The Postgres host port is `${POSTGRES_PORT:-5432}`; set `POSTGRES_PORT` in a root `.env` if 5432 is taken
and point `apps/api/.env` at the same port.

## Working on a feature

- Use `/feature <phase|description>` for anything spanning layers; `/next` to see what's left.
  Do the work in the main session. The only agent is `reviewer`, run once before committing.
- Read only what the change touches: grep first, open the few relevant files, and read
  `docs/architecture.md` by section. App conventions load from `apps/*/CLAUDE.md` and `.claude/rules/`
  automatically; don't re-read them.
- Simplest working solution. No abstraction until there's a second use, no speculative options,
  no comments that restate the code. Prefer extending an existing helper over adding a file.
- Iterate with the single affected test file; run the full `lint`/`typecheck`/`test` once at the end.

## Hard rules

- **npm and uv only.** No pnpm, yarn, pip or poetry. pnpm is blocked on this machine (see Gotchas).
- **Dependencies go in the app that uses them**, never the root `package.json`. The root holds
  only repo-wide tools (`concurrently`, `pyright`).
- **No relative imports across apps.** Web never imports from `apps/api` and the reverse.
  The two talk only over HTTP.
- **API types reach the web only through generated OpenAPI types** in `apps/web/src/lib/api/generated/`
  (`npm run gen-types`). There is no `packages/types`: the architecture has no
  shared packages. Don't hand-write duplicates of API schemas in the web app.
- **Never edit generated files by hand:** `package-lock.json`, `apps/api/uv.lock`,
  `apps/web/src/lib/api/generated/` (generated types), `next-env.d.ts`, `.next/`, and the
  `nextjs-agent-*` blocks in `apps/web/AGENTS.md`. Regenerate them with their tool.
- Run Python tools as `python -m <tool>` through `uv run`, never as bare executables.
- A change is done when `lint`, `typecheck` and `test` pass and any UI change has been
  checked in the browser.

## Gotchas

- Windows Application Control on the dev machine blocks `pnpm.exe`, uv's per-tool `.exe`
  launchers (so `uv run ruff` fails; `uv run python -m ruff` works) and mypy's compiled module.
  That is why the repo uses npm workspaces, npm scripts instead of `make`, and Pyright instead of mypy.
- Pyright runs from the root via npm (`npm run typecheck:api`) and reads `apps/api/.venv`.
  Run `uv sync --directory apps/api` first or every import shows as unresolved.
- Next.js 16 differs from what you may know. Read `apps/web/AGENTS.md` and the docs in
  `apps/web/node_modules/next/dist/docs/` before writing web code.
- `next dev` re-adds the block in `apps/web/AGENTS.md`. Commit it; don't strip it from diffs.
- `typecheck:web` runs `next typegen` before `tsc`, so route types exist; plain `tsc` may fail.
- `lint:web` also runs `prettier --check`. Run `npm run format` before assuming lint is a code bug.
- The `sahi_deal_test` database is made by `infra/postgres/init.sql` only on the container's
  first start. If the volume already existed, run `docker compose down -v` then `npm run db:up`.
- The API has pytest tests and the web has Playwright e2e specs (`npm run test:e2e`); `npm run test` is pytest only.
- Open the app on `localhost`, not `127.0.0.1`: the auth cookie is host-bound and the browser API URL uses `localhost`.
- e2e starts its own servers on ports 3100 (web, production build) and 8100 (API) against the test DB
  `sahi_deal_test`. Don't run pytest and e2e at the same time: pytest downgrades the test DB to base.
  After `test:e2e`, run `npm run build` again before a manual `npm run start` (the e2e build bakes in
  `NEXT_PUBLIC_API_URL=http://localhost:8100`).
- CI runs Node 24; `engines` requires Node 22 or later.
