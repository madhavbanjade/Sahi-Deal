# Sahi Deal: Roadmap

See [architecture.md](architecture.md) for the design.

Each phase takes about 1–2 sessions. A phase is done only when every box is checked, including the **Done gate**:

- [ ] `npm run lint`, `typecheck`, `build` and `test` are green
- [ ] CI is green
- [ ] Checked by hand in the browser where there's UI
- [ ] Reviewed by you

### Phase 1: Monorepo skeleton ✅

- [x] Root: `.gitignore`, `.editorconfig`, `.gitattributes`, `README.md`, root `package.json` (npm workspaces; pnpm is blocked on this machine)
- [x] Root scripts `dev`, `build`, `lint`, `typecheck`, `test`, `format`, `db:up`/`db:down` (npm scripts; no `make` on Windows)
- [x] `apps/web`: Next.js (App Router, TS strict, Tailwind) with a placeholder home page, plus ESLint + Prettier + `tsc --noEmit`
- [x] `apps/api`: uv project, `sahi_deal` package, FastAPI app with `GET /health`, plus ruff + Pyright strict (mypy is blocked on this machine) + pytest (one health test)
- [x] `docker-compose.yml` with Postgres 16 (dev + test DBs), `.env.example` files
- [x] GitHub Actions CI running lint, typecheck and test for both apps
- [x] Done gate

### Phase 2: Database foundation

- [x] Settings via pydantic-settings, async SQLAlchemy engine/session
- [x] Models: users, categories, stores, products, reviews, scrape_runs (constraints, generated `discount_pct`, indexes, pg_trgm)
- [x] Alembic setup + initial migration; `npm run migrate`
- [x] Seed script: 3 categories + placeholder stores; `npm run seed`
- [x] pytest fixture: migrated test DB, rolled back after each test; model/constraint tests
- [ ] Done gate

### Phase 3: Web ↔ API wiring + UI foundation

- [x] CORS configured; `npm run gen-types` (openapi-typescript → `apps/web/src/lib/api/generated/`) + typed fetch helper
- [x] CI check that the generated types are up to date
- [x] shadcn/ui init; design direction via frontend-design skill (colors, type, spacing)
- [x] App shell: header (logo, search slot, auth slot), footer, responsive layout
- [x] Home page reads `/health` through the typed client (proves the wiring)
- [ ] Done gate

### Phase 4: Auth API

- [x] argon2 hashing; JWT session cookie (httpOnly, SameSite=Lax, 7d)
- [x] `POST /auth/signup`, `POST /auth/login`, `POST /auth/logout`, `GET /auth/me`
- [x] `current_user` dependency (required and optional variants)
- [x] Tests: happy paths, duplicate email, bad password, missing/expired cookie
- [ ] Done gate

### Phase 5: Auth UI

- [x] `/signup` and `/login` pages (shadcn form + client and server validation)
- [x] Header shows signed-in user, or Sign in / Sign up; logout works
- [x] Error states (wrong password, email taken)
- [x] Playwright e2e: sign up → sign out → sign in
- [ ] Done gate

### Phase 6: Scraper framework (fake store)

- [x] `BaseScraper` + `ScrapedProduct` DTO (price/category validation)
- [x] `ingest`: registry, upsert by (store_id, external_id), mark missing inactive, `scrape_runs` row, low-count warning
- [x] `worker.py` loop (interval per store) + `npm run scrape -- <slug>`
- [x] Fixture-based "demo store" adapter + tests (parse, upsert, deactivate, staleness)
- [ ] Done gate

### Phase 7: First real store adapter(s)

- [x] **Blocked on you:** 2–3 Kathmandu Valley store URLs (plain HTML), with ToS/robots.txt confirmed
- [x] Adapter per store + saved HTML fixtures + parse tests
- [x] robots.txt check, custom user agent, delay between requests, retry/backoff
- [ ] Live run once by hand; products land in the DB
- [ ] Done gate

### Phase 8: Deals API

- [x] `GET /deals`: deal predicate (active, discounted, not stale), `q` trigram search, filters, sorts, pagination
  (saved items deferred: not in the data model yet; needs its own design)
- [x] `GET /deals/{id}`, `GET /categories`, `GET /stores`
- [x] Tests for each filter and sort, combinations, staleness exclusion and pagination edges
- [ ] Done gate

### Phase 9: Deals UI: browse

- [x] Deal card (image via `next/image`, prices, discount badge, store, source site)
- [x] `/deals` grid with `revalidate: 60` and pagination
- [ ] Home: search bar, category tiles, top discounts, hero section, save items button at nav
  (all built except save items: not in the data model yet, same as Phase 8)
- [x] Loading skeletons + empty state
- [ ] Done gate

### Phase 10: Deals UI: search, filter, sort, detail

- [x] Filter sidebar (category, store, price range, min discount) + sort dropdown, all kept in URL params
- [x] Header search → `/deals?q=`
- [x] `/deals/[id]` detail page with "Go to store" link
- [x] Playwright e2e: search → filter → sort → open deal
- [ ] Done gate

### Phase 11: Reviews

- [ ] API: list (public), create/update/delete (auth, owner-only, one per user per product); `rating_avg`/`review_count` updated in the same transaction
- [ ] API tests (permissions, uniqueness, aggregate correctness)
- [ ] UI: review list + form on the detail page (sign-in prompt if logged out), stars on cards
- [ ] Playwright e2e: leave review → rating updates
- [ ] Done gate

### Phase 11b: Store coverage (1 category → 10 stores → 10 products)

- [x] Generic Shopify + WooCommerce readers; `stores.platform` and `stores.category_id`
- [x] Top-10 sticky picks per store in `ingest`
- [x] Live run: Caliber Shoes (WooCommerce), 63 sale items found, 10 kept
- [x] Browser reader (free, no AI): headless Chromium + crossed-out-price cards; live 2026-12-15 on Hukut, CG Digital, Vhandar, Smartdoko, Brandhouse (10 each)
- [x] Daraz: Beauty channel store + 12.12 Grand Year-End Sale (11-20 Dec 2026) as a sale event in "Sales running now"
- [ ] Reach 10 stores per category, favouring well-known platforms (2026-12-15 live: clothing 3, electronics 3, food 2, beauty 2 + Daraz 12.12 mixed); user approves the list
- [ ] Sale calendar: add each big sale (11.11, Dashain/Tihar, New Year, winter) to `SALE_EVENTS` with its campaign page when announced
- [ ] Price drop since yesterday (API + UI), same-product match by brand + model
- [ ] Done gate

### Phase 12: Polish + release check

- [ ] Error pages (404/500), API error toasts
- [ ] Responsive pass (mobile first), accessibility pass (keyboard, contrast, alt text)
- [ ] Full Playwright suite + full browser walkthrough
- [ ] README: setup, commands, how to add a store adapter
- [ ] Done gate
