---
paths:
  - "apps/api/src/sahi_deal/db/**"
  - "apps/api/alembic/**"
---

# Database (SQLAlchemy 2.0 + Alembic, Postgres 16)

The data model is in docs/architecture.md.

## Models

- Use typed declarative models: `Mapped[...]` with `mapped_column(...)`. No legacy `Column` style.
- Prices are `Numeric(12, 2)`, never float. Currency is `NPR`.
- Timestamps are `DateTime(timezone=True)` with a server default of `now()`.
- Enforce rules in the database too: unique constraints, `CHECK` constraints (rating 1–5), foreign keys
  with an explicit `ondelete`. `discount_pct` is a generated column; never write it from Python.
- Name constraints and indexes explicitly through the metadata naming convention so migrations stay stable.

## Sessions and repositories

- Async only: `AsyncSession` on asyncpg. No sync engine except inside Alembic if needed.
- Repositories take the session; they never commit. The request (or the ingest run) owns the transaction.
- Load relationships explicitly (`selectinload`). Lazy loading fails under async, so don't rely on it.

## Migrations

- Every schema change gets a new Alembic revision: autogenerate it, then read and fix it by hand.
  Autogenerate misses extensions (`pg_trgm`, `citext`), generated columns and GIN indexes; write those yourself.
- Never edit a migration that has been committed. Add a new one.
- Every revision has a working `downgrade()`. Prove it once: `npm run migrate`, then
  `uv run --directory apps/api python -m alembic downgrade -1` and `npm run migrate` again.
- Create with `npm run migrate:new -- "message"`, apply with `npm run migrate`. CI runs `alembic check`
  and fails if the models and migrations disagree.
