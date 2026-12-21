# Baseline architecture (as implemented)

Snapshot of the code on `main` at b7633df (2026-12-17, after phase 10 "deals UI"). Describes what IS
built. The original plan is `docs/architecture.md`; gaps are listed at the end.

## 1. Processes and modules

Three runtime processes plus CLIs; web and API talk only over HTTP.

| Process | Entry                                                                                                                                                | Notes                                             |
| ------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------- |
| API     | `apps/api/src/sahi_deal/main.py` (`create_app()`), `python -m sahi_deal` (uvicorn 127.0.0.1:8000, reload)                                            | FastAPI, async SQLAlchemy + asyncpg               |
| Worker  | `python -m sahi_deal.worker [slug]` (`npm run worker`, `npm run scrape -- <slug>`)                                                                   | Separate process, never inside the API            |
| Web     | `apps/web` Next.js 16 App Router, `cacheComponents: true`, `partialPrefetching: true`                                                                | Server components fetch; client components mutate |
| CLIs    | `sahi_deal.db.seed` (`npm run seed`), `db.sample_data` (`seed:sample`, dev only), `db.e2e_seed` (Playwright only), `sahi_deal.openapi` (`gen-types`) |                                                   |

### API package `sahi_deal` (import direction enforced by convention)

`api -> services -> db` and `worker -> ingest -> (scrapers, db)`. `scrapers` imports no db/services/api.

- `config.py` - `Settings` (pydantic-settings, only env reader, `.env`): `database_url`, `test_database_url`,
  `sql_echo`, `cors_origins` (JSON list, `*` rejected, trailing `/` stripped), `jwt_secret` (>=32 chars;
  dev default rejected when `cookie_secure`), `jwt_algorithm` = HS256, `session_ttl_days` = 7, `cookie_secure` = false.
  `SESSION_COOKIE_NAME = "sahi_session"` is a constant. `get_settings()` is `lru_cache`d.
- `api/` - routers + Pydantic v2 schemas: `health.py`, `auth.py`, `deals.py`; `deps.py` holds DI
  (`get_session` with `scope="function"` so the txn commits/rolls back before the response is sent,
  `get_auth_service`, `get_deal_service`, `CurrentUser`, `OptionalUser`). `ErrorResponse{detail}` lives in `api/auth.py`.
- `services/` - `AuthService` (auth.py), `DealService` (deals.py), `PasswordHasher`/`TokenCodec` (security.py),
  domain errors (errors.py). Services never import FastAPI and never commit.
- `db/` - `base.py` (DeclarativeBase + naming convention), `models.py`, `session.py` (engine, sessionmaker with
  `expire_on_commit=False`, `get_session` = one session/txn per request), `errors.py` (`UniqueViolationError(constraint)`),
  `repositories/`: `users.py` (`get_by_email`, `get_by_id`, `create`, `update_password_hash`, `EMAIL_UNIQUE_CONSTRAINT`),
  `deals.py` (read queries), `products.py` (ingest writes), `stores.py` (due stores, runs, category lookup).
- `scrapers/` - `base.py` (`ScrapedProduct`, `BaseScraper`, `HttpScraper`, helpers), adapters `demo.py`, `kapadaa.py`, `mudita.py`.
- `ingest/` - `registry.py` (`SCRAPERS` dict `scraper_key -> class`, `get_scraper`), `runner.py` (`ingest`, `run_store`).
- `worker.py` - poll loop.
- Not present: any reviews router/service/repository, admin module, store/user management.

### Web `apps/web/src`

- `app/layout.tsx`, `app/error.tsx`, `app/not-found.tsx`.
- `app/(site)/` (layout = `SiteShell`, header with search + auth slot): `page.tsx` (home: hero, category tiles,
  top discounts), `deals/page.tsx` (+ `loading.tsx`), `deals/[id]/page.tsx` (+ `loading.tsx`, `not-found.tsx`), `error.tsx`.
- `app/(auth)/` (layout = `AuthHeader`/`AuthFooter`, no header auth slot): `login/page.tsx`, `signup/page.tsx`, `error.tsx`.
- `components/`: `auth/*` (forms, `auth-status` header slot, `logout-button`, inert Google button), `deals/*`
  (`deal-card`, `deal-grid`, `deal-filters`, `pagination`), `home/*`, `layout/*`, `ui/*` (shadcn).
- `lib/api/`: `config.ts` (`BROWSER_API_URL` = `NEXT_PUBLIC_API_URL` ?? `http://localhost:8000`;
  `SERVER_API_URL` = `API_SERVER_URL` ?? `http://127.0.0.1:8000`), `server.ts` (server-only: `api` no cookies,
  `authedApi()` forwards incoming `cookie` header), `client.ts` (`browserApi` with `credentials: "include"`,
  `ApiError{status,detail,issues}`, `unwrap`, `fieldErrors`), `index.ts` (browser-safe re-exports, `Schemas` type),
  `generated/` (openapi-typescript output; never hand-edited).
- `lib/auth/current-user.ts` (`getCurrentUser`, React `cache`, 3 s timeout, null on 401/unreachable),
  `lib/auth/validation.ts`, `lib/forms.ts` (`submitError`, `useFocusFirstInvalid`), `lib/deals.ts`
  (`getDeals`, `getDeal`, `getStores`, `CATEGORIES`, `SORTS`, parsers), `lib/utils.ts` (`cn`, `dealsHref`).
- No `middleware.ts`/`proxy.ts`: no route guards.
- `next.config.ts` `images.remotePatterns`: `kapadaa.com/wp-content/uploads/**`, `mudita.com.np/media/catalog/product/**`.
- e2e: `apps/web/e2e/auth.spec.ts`, `deals.spec.ts` (web :3100, API :8100, DB `sahi_deal_test`).

## 2. Data model (Postgres 16; single migration `20261205_f1fda88e7e2e_initial_schema`)

Extensions: `citext`, `pg_trgm` (created in the migration). Constraint names come from the metadata naming
convention (`pk_`, `uq_`, `ck_`, `fk_`, `ix_`).

| Table         | Columns                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       | Constraints / indexes                                                                                                                                                                                                          |
| ------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `users`       | id BIGINT PK, email CITEXT, password_hash TEXT (argon2id), display_name VARCHAR(80), created_at TZ default now()                                                                                                                                                                                                                                                                                                                                                                              | `uq_users_email`. No role/admin/active column.                                                                                                                                                                                 |
| `categories`  | id INT PK, slug VARCHAR(40), name VARCHAR(80)                                                                                                                                                                                                                                                                                                                                                                                                                                                 | `uq_categories_slug`. Seeded: clothing, food ("Food & Restaurants"), electronics                                                                                                                                               |
| `stores`      | id INT PK, name VARCHAR(120), slug VARCHAR(80), website_url TEXT, logo_url TEXT?, area VARCHAR(80)?, scraper_key VARCHAR(80), scrape_interval_min INT default 360, is_active BOOL default true                                                                                                                                                                                                                                                                                                | `uq_stores_slug`, `uq_stores_scraper_key`, `ck scrape_interval_min > 0`                                                                                                                                                        |
| `products`    | id BIGINT PK, store_id FK->stores CASCADE, category_id FK->categories RESTRICT, external_id VARCHAR(255), product_url TEXT, name TEXT, image_url TEXT?, original_price NUMERIC(12,2), discounted_price NUMERIC(12,2), discount_pct NUMERIC(5,2) GENERATED STORED `coalesce(round((orig-disc)*100/nullif(orig,0),2),0)`, currency VARCHAR(3) default 'NPR', is_active BOOL default true, first_seen_at, last_seen_at (TZ, default now()), rating_avg NUMERIC(3,2)?, review_count INT default 0 | `uq (store_id, external_id)`; ck original_price > 0, discounted_price >= 0, review_count >= 0; `ix_products_deal_listing (is_active, category_id, discount_pct)` (ascending); `ix_products_name_trgm` GIN gin_trgm_ops on name |
| `reviews`     | id BIGINT PK, user_id FK->users CASCADE, product_id FK->products CASCADE (indexed), rating SMALLINT, comment TEXT?, created_at                                                                                                                                                                                                                                                                                                                                                                | `uq (user_id, product_id)`, ck rating BETWEEN 1 AND 5. **Table only; no code writes or reads it.** No `updated_at`.                                                                                                            |
| `scrape_runs` | id BIGINT PK, store_id FK->stores CASCADE, started_at default now(), finished_at?, status VARCHAR(16) default 'running', items_found INT 0, items_upserted INT 0, error TEXT?                                                                                                                                                                                                                                                                                                                 | ck status IN (running, success, error); `ix (store_id, started_at)`                                                                                                                                                            |

ORM: typed `Mapped[...]`; relationships `User.reviews`, `Store.products`, `Product.store/category/reviews`,
`Review.user/product` (all `passive_deletes`). Async: relationships are loaded explicitly (`contains_eager`).
`rating_avg`/`review_count` are never updated by any code today (always NULL / 0).

**Deal predicate** (`db/repositories/deals.py::_deals`): `products.is_active AND stores.is_active AND
discounted_price < original_price AND last_seen_at > now() - 2 * stores.scrape_interval_min minutes`.
Applied to both list and detail.

Seeded stores (`db/seed.py`, idempotent upsert by slug): `demo-store` (scraper `demo`, inactive, Kathmandu),
`kapadaa` (clothing, active), `mudita` (electronics, active); all 360-min interval; no `logo_url`.

## 3. API surface

All JSON; errors are `{"detail": str}` (422 is FastAPI's default list form). Money = decimal string, NPR.
CORS: `cors_origins` (default `http://localhost:3000`, `http://127.0.0.1:3000`), credentials on,
methods GET/POST/PATCH/DELETE/OPTIONS, header `Content-Type` only.

| Method path            | operation_id    | Auth                         | Input                                                                                                                                                                                                                                                                                                                                                               | 2xx                                        | Errors                                                      |
| ---------------------- | --------------- | ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------ | ----------------------------------------------------------- |
| GET `/health`          | get_health      | none                         | -                                                                                                                                                                                                                                                                                                                                                                   | 200 `{status:"ok"}` (no DB)                | -                                                           |
| POST `/auth/signup`    | signup          | none                         | `{email (EmailStr, stripped, <=254), password 8..128 (not stripped), display_name 1..80 stripped}`                                                                                                                                                                                                                                                                  | 201 `UserResponse` + sets cookie           | 409 email taken, 422                                        |
| POST `/auth/login`     | login           | none                         | `{email, password 1..128}`                                                                                                                                                                                                                                                                                                                                          | 200 `UserResponse` + sets cookie           | 401 "Invalid email or password", 422                        |
| POST `/auth/logout`    | logout          | none (works without session) | -                                                                                                                                                                                                                                                                                                                                                                   | 204, clears cookie                         | -                                                           |
| GET `/auth/me`         | get_me          | required                     | cookie                                                                                                                                                                                                                                                                                                                                                              | 200 `UserResponse`                         | 401                                                         |
| GET `/deals`           | list_deals      | none                         | `q` <=100 (trimmed; ILIKE substring OR trigram `<%` with word_similarity_threshold 0.4, txn-local), `category` enum clothing/food/electronics, `store` slug <=80, `min_price`/`max_price` >=0 (on discounted_price), `min_discount` 0..100, `sort` discount_desc (default)/price_asc/price_desc/newest (id tiebreak), `page` 1..1000, `page_size` 1..100 default 24 | 200 `DealPage{items,total,page,page_size}` | 422                                                         |
| GET `/deals/{deal_id}` | get_deal        | none                         | id 1..2^63-1                                                                                                                                                                                                                                                                                                                                                        | 200 `DealResponse`                         | 404 "Deal not found" (missing or fails deal predicate), 422 |
| GET `/categories`      | list_categories | none                         | -                                                                                                                                                                                                                                                                                                                                                                   | 200 `CategoryResponse[]` ordered by name   | -                                                           |
| GET `/stores`          | list_stores     | none                         | -                                                                                                                                                                                                                                                                                                                                                                   | 200 `StoreResponse[]` active only, by name | -                                                           |

Schemas: `UserResponse{id,email,display_name,created_at}`; `CategoryResponse{slug,name}`;
`StoreResponse{slug,name,website_url,logo_url?,area?}`; `DealResponse{id,name,product_url,image_url?,
original_price,discounted_price,discount_pct,currency,rating_avg?,review_count,first_seen_at,last_seen_at,category,store}`.
No PATCH/DELETE routes exist. No reviews, admin, store-management, or scrape-run endpoints.

Error mapping (`main.py::_domain_error_handler`, first match): `NotAuthenticatedError`->401
(`InvalidCredentialsError` subclass), `ForbiddenError`->403 (defined, unused), `NotFoundError`->404
(`DealNotFoundError` subclass in services/deals.py), `ConflictError`->409 (`EmailTakenError`), other `DomainError`->400.

## 4. Auth model

- Credentials: email (citext, case-insensitive unique) + password. argon2id via argon2-cffi defaults; hashing runs in
  threads capped at 4 concurrent (`CapacityLimiter`); unknown-email logins verify a dummy hash (timing-safe);
  outdated hashes are rehashed on login. Signup race on email is caught via `UniqueViolationError` -> 409.
- Session: HS256 JWT `{sub: str(user_id), iat, exp = iat + 7d}`; decode requires exp+sub, sub must be 1..2^63-1.
  No refresh, no revocation list, no server-side session table; logout only clears the cookie (token stays valid until exp).
- Cookie `sahi_session`: HttpOnly, SameSite=Lax, Path=/, no Domain, Max-Age 7d, Secure iff `COOKIE_SECURE`.
  Signup auto-signs-in.
- Resolution: `APIKeyCookie(auto_error=False)` -> `current_user_optional` (None for missing/invalid/expired token or deleted
  user, never raises) -> `current_user` (raises 401). Only `/auth/me` uses it today; `OptionalUser` is unused.
- Web: never sees the token. Server components call `authedApi()` (forwards `cookie` header) -> `getCurrentUser()`;
  header `auth-status` shows the user + logout or login/signup links. Client forms call `browserApi.POST` (`/auth/login`,
  `/auth/signup`, `/auth/logout`), then `router.push("/")` + `router.refresh()`. Same-host requirement: app and API both on
  `localhost` (cookie is host-bound). No route protection anywhere; every page is public.
- "Continue with Google" button is rendered disabled ("Coming soon"); no OAuth backend.

## 5. Roles and permission matrix (as implemented)

There are exactly two actors: **anonymous** and **signed-in user**. No roles, no admin, no ownership checks
(no owned resources are exposed). Operator actions happen only via CLI/DB access.

| Action                                                     | Anonymous       | Signed-in user                          | Operator (shell/DB, no HTTP)                           |
| ---------------------------------------------------------- | --------------- | --------------------------------------- | ------------------------------------------------------ |
| GET /health, /deals, /deals/{id}, /categories, /stores     | yes             | yes                                     | -                                                      |
| POST /auth/signup, /auth/login, /auth/logout               | yes             | yes (login/signup just reissue cookie)  | -                                                      |
| GET /auth/me                                               | 401             | own profile only                        | -                                                      |
| Browse web pages (/, /deals, /deals/[id], /login, /signup) | yes             | yes (login/signup pages not redirected) | -                                                      |
| Create/edit/delete reviews                                 | not implemented | not implemented                         | -                                                      |
| Manage stores, categories, users; view scrape_runs         | no endpoint     | no endpoint                             | seed / worker CLI / SQL                                |
| Trigger a scrape                                           | no              | no                                      | `npm run scrape -- <slug>` (runs even inactive stores) |

## 6. Scraping and ingest

- `ScrapedProduct` (pydantic): external_id 1..255 stripped, category in the 3 slugs, name, `HttpUrl` product/image,
  prices parsed from "Rs. 1,200"/"NPR"/"रु" forms, original > 0, discounted >= 0 and <= original. Invalid cards are logged and skipped (`validated`).
- `BaseScraper.scrape()`: for each `listing_urls()`, fetch -> parse -> follow `next_page()` up to `max_pages` = 50; exceeding it raises (run fails, avoids partial deactivation).
- `HttpScraper`: httpx2 client, UA `SahiDealBot/0.1 (+github url)`, robots.txt per origin (5xx/401/403/unreachable = disallow all;
  4xx = allow all; checks redirect target too), delay max(2 s, Crawl-delay), 3 attempts with exponential backoff on network errors/429/5xx (Retry-After <= 60 s), 20 s timeout.
- Adapters: `DemoScraper` (reads bundled `demo_store.html`, no network), `KapadaaScraper` (clothing, `/shop/`), `MuditaScraper` (electronics, several listing paths).
- `run_store(session, store)`: insert `running` row + commit; scrape; `ingest` = upsert by (store_id, external_id) in batches of 1000
  (sets scraped fields, `is_active=true`, `last_seen_at=now()`; `first_seen_at` only on insert), then deactivate the store's active
  products not seen; empty result changes nothing. Then status success + items_found/upserted; warns on 0 items or < 50% of last
  successful non-empty run. Any exception: rollback, row saved as `error` with `"Type: msg"`; never raises. Second commit at the end.
- Worker loop: every 60 s, `list_due()` = active stores never run or whose latest `started_at` <= now() - interval; each store in its own session, sequentially; DB failures logged and skipped.

## 7. Web data flow and caching

- Deal reads use the cookie-less `api` client inside `'use cache'` functions with `cacheLife({stale:60, revalidate:60, expire:3600})`;
  `getStores` uses `cacheLife("hours")`. `getDeal` maps 404 -> null -> `notFound()`; route id validated as safe positive integer first.
- `/deals` state lives in URL params (`q`, `category`, `store`, `min_price`, `max_price`, `min_discount` from a fixed `DISCOUNTS` list,
  `sort`, `page`); `deal-filters` and header search push new URLs. Home shows top discounts via `getDeals({sort:"discount_desc"})`.
- Deal detail shows image, discount badge, price panel, "Go to store" (new tab, `noopener noreferrer`), store row, last-checked time. No reviews UI.
- Form errors: `ApiError.detail` inline; 422 issues mapped per field via `fieldErrors`.

## 8. Plan vs code gaps (one line each)

- Reviews (plan: `GET /deals/{id}/reviews`, owner-only POST/PATCH/DELETE, rating recompute, review form/UI): only the table and product columns exist.
- Rating on deal cards: `rating_avg`/`review_count` are returned by the API but never populated.
- `ix_products_deal_listing` is ascending on `discount_pct`; plan said `discount_pct DESC`.
- Plan says web uses `revalidate: 60`; code uses `'use cache'` + `cacheLife` (60 s stale/revalidate, 1 h expire).
- Plan says adapters use httpx; code uses `httpx2`.
- `ForbiddenError` (403) and `OptionalUser` exist but nothing uses them; CORS allows PATCH/DELETE with no such routes.
- `stores.logo_url` is in the schema/API but seeded as NULL; `area` is NULL for the live stores.
- Google sign-in shown in the UI is inert; no OAuth in the API.
- `docs/architecture.md` milestone/open-item sections are historical; stores were chosen (kapadaa, mudita), no food store yet.
