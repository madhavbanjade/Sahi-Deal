---
paths:
  - "**/*.spec.ts"
  - "**/*.test.ts"
  - "apps/api/tests/**"
---

# Testing

## Web (TypeScript)
- `*.spec.ts` files are Playwright end-to-end tests in `apps/web/e2e/`, one file per main flow
  (auth, browse/search/filter, reviews).
- `*.test.ts` is reserved for unit tests. No unit runner is installed yet; ask before adding one.
- Select elements by role and accessible name (`getByRole`, `getByLabel`), not CSS classes or test ids.
- No fixed waits (`waitForTimeout`). Rely on Playwright's auto-waiting assertions.
- Each test creates the data it needs, such as a new user with a unique email. No order dependence between tests.

## API (pytest)
- Files are `test_*.py` and mirror the package layout. Shared fixtures go in `conftest.py`.
- Database tests use the real Postgres test DB (`TEST_DATABASE_URL`), rolled back after each test. Don't mock the DB.
- Hit endpoints through `httpx.AsyncClient`. Test the HTTP contract: status code and response body.
- Scraper tests parse saved HTML from `tests/fixtures/<store-slug>/`. No live network calls, ever.
- Cover the failure paths, not just the happy path: 401, 403, 404, 409 and validation errors.

## Both
- A bug fix comes with a test that fails without the fix.
- Run a single file while iterating, then the full suite before calling the work done.
