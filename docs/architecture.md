# Sahi Deal: Architecture (v1 MVP)

## Context

The brief is in the Notion page "Sahi Deal" (Notes database). Sahi Deal collects the cheapest current offers on clothing, food/restaurants, electronics and beauty from registered stores in the Kathmandu Valley. A user looks for a product. If that product is on offer, they see its image, name, original price, discounted price, discount %, source website and store. v1 is English only and its data comes from store websites. Features: sign up / sign in, product fetching, sort / filter / search, and customer reviews.

The repo (`C:\Users\Admin\Desktop\Sahi-Deal`) is empty apart from `sahi-deal.txt`, so everything here is new. Decisions made with the user:

- **DB layer:** Postgres with **SQLAlchemy 2.0 + Alembic**. Prisma is dropped because its Python client is no longer maintained.
- **Data source:** one **scraper adapter per store**, run on a schedule.
- **Roles:** **shoppers only**. Developers add stores through a seed file. There is no admin UI.
- **Reviews:** on **products/deals** (1–5 rating + comment).
- **Scope:** MVP cuts applied: 2 apps, no shared packages, no Turborepo. Cheap safeguards against 10x load are built in from day one.

Every feature must be typed, tested, linted and checked by hand in the browser before it counts as done.

## Monorepo layout (2 apps, 0 shared packages)

npm workspaces run the web side and uv runs the Python side. Root `package.json` scripts give one command set: `dev`, `build`, `lint`, `typecheck`, `test`, `format`, `db:up` (later `migrate`, `seed`, `scrape`, `gen-types`), each with `:web` / `:api` variants. Python tools are invoked as `python -m <tool>`.

> **Machine constraints (decided in Phase 1):** Windows Application Control on the dev machine blocks the native `pnpm.exe`, uv's per-tool `.exe` launchers, and mypy's compiled module. So the repo uses npm workspaces instead of pnpm, root npm scripts instead of a Makefile (`make` isn't available on Windows), `python -m` invocations, and **Pyright strict** instead of mypy.

```
sahi-deal/
├─ apps/
│  ├─ web/                 Next.js (App Router) + TS + Tailwind + shadcn/ui
│  │  └─ src/lib/api/      typed fetch helper; generated/ holds OpenAPI types (openapi-typescript)
│  └─ api/                 one Python package `sahi_deal` (uv)
│     ├─ src/sahi_deal/
│     │  ├─ config.py      pydantic-settings
│     │  ├─ db/            SQLAlchemy models, async session, repositories
│     │  ├─ api/           FastAPI routers + Pydantic schemas
│     │  ├─ services/      auth, deals, reviews (OOP service classes)
│     │  ├─ scrapers/      BaseScraper + per-store adapters (pure: HTML → DTO, no DB)
│     │  ├─ ingest/        adapter registry + upsert/staleness logic
│     │  ├─ worker.py      entry point: loop over stores, sleep, repeat
│     │  └─ main.py        entry point: FastAPI app
│     ├─ alembic/
│     └─ tests/            pytest (+ HTML fixtures for scrapers)
├─ docker-compose.yml      Postgres 16 (dev + test DBs)
├─ package.json (npm workspaces + root scripts)
└─ .github/workflows/ci.yml
```

**Dependency direction (no cycles):**

- `api → services → db`
- `worker → ingest → (scrapers, db)`
- `scrapers` imports nothing from `db`, `services` or `api`.

The web types are generated from the API's OpenAPI spec, in one direction only. CI regenerates them and fails if they have drifted.

## Data model (Postgres)

- **users**: id, email (unique, citext), google_sub (unique; null until the account signs in with Google), display_name, avatar_url, created_at
- **categories**: id, slug (`clothing`, `food`, `electronics`, `beauty`), name
- **stores**: id, name, slug, website_url, logo_url, area, scraper_key, scrape_interval_min, is_active
- **products**: id, store_id, category_id, external_id, product_url, name, image_url, original_price, discounted_price, `discount_pct` (generated), currency `NPR`, is_active, first_seen_at, last_seen_at, `rating_avg`, `review_count` (stored on the row and updated when a review is written), `ends_at` (null: the UI shows "No end date"), description, details (jsonb)
  - unique (store_id, external_id)
  - index (is_active, category_id, discount_pct DESC)
  - pg_trgm GIN index on name
- **reviews**: id, user_id, product_id, rating (1–5 check), comment, created_at. Unique (user_id, product_id).
- **scrape_runs**: id, store_id, started_at, finished_at, status, items_found, items_upserted, error
- **price_history**: (product_id, day) primary key, price: the day's lowest price, written by every scrape
- **saved_offers**: (user_id, product_id) primary key, price_at_save, saved_at
- **sale_events**: id, slug, name, ends_at; **sale_event_stores**: (sale_event_id, store_id). Entered by hand.
- **newsletter_subscribers** (email unique), **price_alerts** (email, product_id, below_price; unique email + product), **offer_reports** (product_id, note), **search_log** (q, at)

**A product shows as a deal only when** it is `is_active`, its store is `is_active`, it has `discounted_price < original_price`, and it has `last_seen_at > now() - 2 × store.scrape_interval_min`. The last check is the staleness guard, so outdated prices never show.

## Backend (FastAPI, OOP)

- Layered design: routers → service classes → repository classes → SQLAlchemy async session (asyncpg). Pydantic v2 sits at the edges.
- **Auth:** Google only. `/auth/google/start` redirects to Google; `/auth/google/callback` checks the state cookie, exchanges the code and signs the user in (matching by Google `sub`, then by verified email). Also `/auth/logout`, `/auth/me`. The session is one signed JWT (7-day expiry) in an httpOnly, SameSite=Lax cookie.
- **Deals:** `GET /deals` takes:
  - `q`: trigram name search
  - filters: `category`, `store` (repeatable), `min_price`, `max_price`, `min_discount`,
    `ending_within_days`, `sale` (a running sale event's slug)
  - `sort`: `discount_desc` (default), `price_asc`, `price_desc`, `newest`, `ending_soon`
  - page / page_size (offset for now, can switch to keyset later)
  - each item carries `ends_at` (null shows as "No end date") and `is_saved` for the signed-in user
- `GET /deals/{id}`, `GET /deals/{id}/similar`, `GET /categories`, `GET /categories/stats`,
  `GET /stores` (with deal counts), `GET /searches/popular` (last 7 days of `search_log`).
- **Compare:** `GET /compare?product_id=|q=`: the best trigram match per shop in the same category,
  cheapest first. `GET /compare/{id}/history`: the daily lowest price over 30 days. Summary tiles and
  sorting are computed in the web.
- **Sale events:** `GET /sale-events`: running events with shop and offer counts and the top offers.
- **Saved:** `GET /me/saved` (offer, price when saved, ended or not), `PUT`/`DELETE /me/saved/{id}`.
- **Signups:** `POST /newsletter`, `POST /price-alerts`, `POST /deals/{id}/reports`, each 201.
  Saved now; emails are sent later.
- **Reviews:** `GET /deals/{id}/reviews`; `POST/PATCH/DELETE` need auth and are owner-only. Each one recalculates `rating_avg` and `review_count` in the same transaction.
- `GET /health`. CORS is limited to the web origin.

## Scrapers + worker

- Abstract class `BaseScraper`: `listing_urls()`, `parse(html) -> list[ScrapedProduct]`. `ScrapedProduct` is a Pydantic model that validates prices and the category mapping. Adapters use httpx + selectolax and only target stores that serve plain HTML. Playwright is deferred.
- Runs are polite: they respect robots.txt, use a custom user agent, wait between requests and retry with backoff.
- Generic platform readers (`scrapers/platforms.py`) read the JSON that Shopify (`/products.json`) and WooCommerce (Store API, `on_sale=true`) publish. A store with `stores.platform` set needs no adapter code: its row gives the URL, the platform and `category_id`.
- Browser reader (`platform = 'browser'`): for stores that render products with JavaScript. The worker checks robots.txt, then runs `apps/api/browser/read_sales.mjs` (Node + Playwright, headless Chromium) on the store's `website_url`. It reads every product card with a link, an image, a crossed-out price and a lower current price, so no per-store code is needed. A store that sells several categories gets the URL of its section for our category. Each store's image host must be in `apps/web/next.config.ts` `images.remotePatterns`.
- Sale campaigns (e.g. Daraz 12.12): a browser store with no category reads the campaign page, and each product's category is guessed from keywords in its name (`guess_category`; unmatched names are skipped). `SALE_EVENTS` in `db/seed.py` names the sale, its end date and its stores, which feeds "Sales running now" on Home and `/deals?sale=<slug>`. Link query strings are reduced to product-id parameters, so a product keeps the same `external_id` across runs.
- Top 10, sticky: each run keeps at most 10 discounted products per store active. Yesterday's picks that are still discounted stay, and free slots go to the biggest new discounts, so the same products are tracked day to day.
- `ingest`: the registry picks the platform reader, or maps `scraper_key` to its adapter. Products are upserted by (store_id, external_id), and products missing from a run are marked inactive, except after a run that finds nothing (more likely a broken page than an empty store; the staleness guard covers it). A `scrape_runs` row is written each time. A run is flagged (logged warning) when it finds 0 items or fewer than 50% of the last run.
- `worker.py` is its own process, never inside the API, so scaling the API doesn't duplicate jobs. It loops over active stores whose interval has passed, runs them one at a time, then sleeps. `npm run scrape -- <slug>` runs one store on demand.
- Each adapter is tested against saved HTML fixtures, with no live network calls in CI.

## Frontend (apps/web)

- Built with Next.js App Router, TypeScript strict, Tailwind and shadcn/ui. The frontend-design skill guides the look. Context7 (it needs authenticating first) supplies current docs.
- **Pages:**
  - home: search bar, category tiles, top discounts
  - `/deals`: grid with filter sidebar, sort dropdown and pagination, all kept in URL params
  - `/deals/[id]`: details, "Go to store" link, reviews
  - `/login` and `/signup`
- **Deal card:** image, name, struck-through original price, discounted price, discount % badge, store name/logo, source website and star rating.
- Data loads in server components with `revalidate: 60` on deal fetches. Store images go through `next/image` (remote patterns per store). The header calls `/auth/me` on every page (uncached, behind Suspense) to show the signed-in user; only the review form requires sign-in. There is no route middleware. The browser calls the API directly with credentials, so the API host must be on the same hostname as the web app (`localhost` in dev), because the cookie has no Domain and is SameSite=Lax. Production needs a reverse proxy or rewrite putting both under one origin, or a `COOKIE_DOMAIN` setting in the API (deferred).

## Quality gates (every feature)

- **Python:** ruff (lint + format), Pyright (strict), pytest + httpx AsyncClient against the real Postgres test DB.
- **Web:** ESLint, Prettier, `tsc --noEmit`, Playwright e2e for the main flows.
- **CI:** all of the above plus a check that the generated types match the API.
- **Manual:** each finished feature is checked by hand in Chrome (Claude in Chrome), with screenshots in the report.

## Milestones (each ends with gates green + a browser check + your review)

1. **Scaffold + DB:** repo tooling, docker Postgres, CI, models and first migration, seed of categories plus 2–3 stores, web ↔ API `/health`.
2. **Auth:** API endpoints, web signup/login/logout, cookie session.
3. **Scraper + Deals API:** first store adapter, ingest, worker, `/deals` search/filter/sort/paginate with tests.
4. **Deals UI:** home, results grid, filters/sort/search, deal detail.
5. **Reviews + polish:** reviews API + UI, rating on cards, empty/error/loading states, responsive layout, accessibility pass, Playwright e2e.

## Open item before Milestone 3

I need the actual Kathmandu Valley store websites to target: 2–3 that serve plain HTML, ideally one per category. Please also confirm that scraping them is allowed (ToS / robots.txt).

## Verification

- `npm run db:up && npm run migrate && npm run seed`, then `npm run dev`. Web runs at :3000 and the API at :8000 (`/docs`).
- `npm run lint`, `npm run typecheck`, `npm run build` and `npm test` pass, and CI is green.
- `npm run scrape -- <slug>` fills products, and the deals show up in the UI. Stopping the worker past 2 intervals hides them (staleness guard).
- Browser walkthrough: sign up, search, filter by category and discount, sort, open a deal, leave a review (the card rating updates), sign out.
