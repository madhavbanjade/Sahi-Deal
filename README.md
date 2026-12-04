# Sahi Deal

Find the cheapest current offers on clothing, food and electronics from stores in the Kathmandu Valley.

- Design: [docs/architecture.md](docs/architecture.md)
- Plan: [docs/roadmap.md](docs/roadmap.md)

## Layout

```
apps/web   Next.js (App Router, TypeScript, Tailwind)
apps/api   FastAPI (Python 3.12, uv)
```

## Prerequisites

- Node.js 22+ (npm)
- [uv](https://docs.astral.sh/uv/) on your `PATH`
- Docker (for Postgres)

## Setup

```sh
npm install                       # web dependencies (npm workspaces)
uv sync --directory apps/api      # api dependencies
npm run db:up                     # Postgres 16 on :5432 (dev + test DBs)
```

## Commands (run from the repo root)

| Command | What it does |
|---|---|
| `npm run dev` | Web on :3000 and API on :8000 together |
| `npm run build` | Production build of web, wheel build of api |
| `npm run lint` | ESLint + Prettier (web), Ruff lint + format check (api) |
| `npm run typecheck` | `tsc --noEmit` (web), Pyright strict (api) |
| `npm run test` | pytest (api) |
| `npm run format` | Auto-format both apps |
| `npm run db:up` / `db:down` | Start / stop Postgres |

Each command also has `:web` / `:api` variants, e.g. `npm run lint:api`.
