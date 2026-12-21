# 06 - Port plan: category restructure onto the redesigned main

Branch: `feature/categories-on-redesign` (from `ee52fbe`). Source of the old work: `feature/category-restructure`
(`ea6bd13`, forked from `b7633df`). Alembic head to chain after: `a49725bef795`.

> Limitation: this plan was written without shell access, so the old branch was not diffed file by file.
> The port list in section 6 is based on the summary of the old branch plus the current code. Before each
> phase, the implementer confirms with `git show feature/category-restructure:<path>` and
> `git diff b7633df feature/category-restructure -- apps/api`.

## 0. Hard rule: the UI does not change

- No edits under `apps/web/src` except the regenerated `apps/web/src/lib/api/generated/` (`npm run gen-types`).
  No new components, pages, styles or hardcoded category lists.
- So every endpoint the web calls keeps its current response shape. New things are **additive** (new
  optional query params, new fields, new endpoints) and nothing on screen changes just because the data changed
  (no extra pills or tabs, no renamed labels).
- Proof at the end of each phase: `npm run typecheck:web` passes after `gen-types`, and the generated
  `openapi.json` diff only **adds** things. Nothing is removed or renamed.

## 1. What on main overlaps or conflicts with the old design

### 1.1 What the web reads today (it must keep working)

| Web call (`apps/web/src/lib/deals.ts`)                                                                      | Where it's used                                                                                                                | What it expects                                                                                                       |
| ----------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------- |
| `GET /categories`                                                                                           | footer links (`site-footer.tsx`)                                                                                               | `[{slug,name}]`, **one link per row**                                                                                 |
| `GET /categories/stats`                                                                                     | `/deals` category pills (one pill per row), home `CategoryExplorer` tabs (one tab per row)                                     | `[{slug,name,deal_count,store_count,avg_discount}]`. Today exactly 4 rows, ordered by name                            |
| `GET /deals?category=`                                                                                      | `/deals`, home explorer                                                                                                        | `category` is an **OpenAPI enum** `clothing                                                                           | food | electronics | beauty`. The web derives `CategorySlug`from it, and`CATEGORIES: Record<CategorySlug, {name, blurb}>`is a hardcoded web map keyed by that enum. **Adding a slug to the enum breaks`typecheck:web`.** Removing one breaks it too. |
| `GET /deals` other params                                                                                   | `/deals`, home                                                                                                                 | `q, store[], min_price, max_price, min_discount, ending_within_days, sale, sort (incl. ending_soon), page, page_size` |
| `DealResponse.category`                                                                                     | deal detail breadcrumb plus "See all X offers" (`/deals?category=${slug}`), saved list, compare header ("More {name} on sale") | `{slug,name}` of a category the `/deals?category=` filter understands                                                 |
| `GET /sale-events`                                                                                          | home "Sales running now", header hot link (first item), `/deals?sale=` banner                                                  | `[{slug,name,ends_at,store_count,deal_count,top_offers}]`, soonest end first                                          |
| `GET /compare`, `/compare/{id}/history`, `/deals/{id}/similar`, `/stores`, `/me/saved`, `/searches/popular` | various                                                                                                                        | unchanged                                                                                                             |

Consequence: the web can only ever show the four existing top-level categories, under their current slugs and
names. Subcategories, "Other", brands and campaign lists exist in the API only. That's fine because there's no
frontend phase.

### 1.2 Category: main vs the old design

- Main: `categories(id, slug, name)` is flat with 4 rows: `clothing` "Clothing", `food`, `electronics`, `beauty`
  "Beauty & Cosmetics". Migration `8de12bf203df` added `stores.platform` and `stores.category_id` (FK RESTRICT):
  "the category every product of a platform store gets". The registry passes that slug to the platform readers.
- Also on main: `ScrapedProduct.category` is a `Literal` of the 4 slugs (`scrapers/base.py`), and the
  `BrowserScraper` guesses the category of a mixed sale page item (`guess_category`, regex keyword lists in
  `scrapers/platforms.py`), **skipping** items it can't place. `ingest/compare.py` uses
  `Product.category_id` and `COMPARE_CATEGORIES = ("electronics",)`. `similar`/`same_product` match on
  `Product.category_id ==`.
- Old design: top level was Fashion/Electronics/Beauty/Food/Other, and `products.category_id` pointed at the
  **leaf**.
- Conflicts:
  1. "Fashion" vs `clothing`/"Clothing". Renaming the slug breaks the web enum. Renaming the display name
     changes the visible pill, footer and breadcrumb text. **Keep `clothing`/"Clothing"** as the
     Fashion root (see Q1).
  2. "Other" as a fifth top-level would add a pill, a tab and a footer link, and the enum change would break
     the web typecheck. **Other exists in the DB and the API tree but is hidden from the existing endpoints**
     (see Q2).
  3. Pointing `category_id` at the leaf would change `DealResponse.category` to a subcategory (for example
     "Shoes"). The breadcrumb text would change, and `/deals?category=shoes` falls back to "All", so the
     breadcrumb link and the similar/compare scoping would break. **Decision: `products.category_id` stays the
     top-level category, and a new nullable `products.subcategory_id` holds the leaf** (section 2).

### 1.3 SaleEvent vs Campaign

|                | main `SaleEvent`                                               | old `Campaign`                               |
| -------------- | -------------------------------------------------------------- | -------------------------------------------- |
| fields         | slug, name, `ends_at` NOT NULL                                 | slug, name, starts_at, ends_at               |
| link to offers | `sale_event_stores` (all of a store's offers)                  | `offer_campaigns` (per offer, by name match) |
| API            | `GET /sale-events` (running = `ends_at > now`), `/deals?sale=` | `GET /campaigns`, `/deals?campaign=`         |
| web            | reads it (home, header, `/deals` banner)                       | nothing                                      |

**Recommendation: reuse `SaleEvent` as the campaign concept, extending it additively.** No separate
`campaigns` table.

- Same concept: a named sale with an end date that groups offers. Two tables would let "Daraz 12.12" and
  "11.11" live in different places, and `/deals` would need two near-identical filters.
- The web already has a UI for it ("Sales running now", `?sale=` banner). A campaign that is running and has
  offers shows up there with **no UI change**, which a separate campaigns table never could.
- What's missing is small and additive: a start date (`starts_at`, null = already started, so the existing Daraz
  row is unaffected) and an offer-level link table (`sale_event_products`) for name-match linking. An offer
  belongs to an event if its store is in `sale_event_stores` **or** it is in `sale_event_products`.
- One cost: events become visible in the existing UI as soon as they run, so empty seeded events must not show
  (see 3.5 and Q3).

Alternative considered: a separate `campaigns` + `offer_campaigns`, ported verbatim. Rejected because it
duplicates the concept, gives users nothing (no UI), and leaves `?sale=` and `?campaign=` diverging.

## 2. Data model (one additive migration)

Revision `<new>`, `down_revision = "a49725bef795"`, message "category tree and sale event links".

**categories** (existing rows stay; they become the roots):

- `parent_id INT NULL` FK `categories.id` `ON DELETE RESTRICT`, index.
- `position SMALLINT NOT NULL DEFAULT 0`.
- `keywords TEXT[] NOT NULL DEFAULT '{}'` (use whatever type the old branch used if it differs; keep the
  same type so its classifier ports unchanged).
- `UNIQUE (id, parent_id)` (name `uq_categories_id_parent_id`), the target of the composite FK below.
- Two levels only: root (`parent_id` null) and child. The seed enforces this, and so does the composite FK
  on products.

**products**:

- `subcategory_id INT NULL`. Composite FK `(subcategory_id, category_id) → categories(id, parent_id)`
  `ON DELETE RESTRICT` (MATCH SIMPLE: null is allowed). The DB guarantees the subcategory is a child of the
  product's category. Index `ix_products_subcategory_id`.
- `needs_review BOOLEAN NOT NULL DEFAULT false`.
- `brand VARCHAR(80) NULL` (ships empty).

**sale_events**:

- `starts_at TIMESTAMPTZ NULL` (null = started). `ends_at` stays NOT NULL (the web type
  `ends_at: string` must not become nullable).

**sale_event_products** (new): `sale_event_id` FK CASCADE, `product_id` FK CASCADE, PK both,
index on `product_id`.

How existing data maps (the migration is DDL only, with no data rewrites):

- The 4 categories become roots unchanged. All products keep `category_id`. They get `subcategory_id` NULL and
  `needs_review` false, and the next scrape fills in the subcategory.
- `stores.category_id` is unchanged (it still means the root).
- The `daraz-12-12-2026` sale event gets `starts_at` NULL, so its behaviour is identical.
- `downgrade()` drops only what this revision added (required by `.claude/rules/database.md`). It is never run
  against real data.

Seed changes (`db/seed.py`, idempotent, never deletes rows):

- `CATEGORIES` becomes roots plus children: `clothing` (Fashion children), `electronics`, `beauty`, `food`, and new root
  `other` "Other" (position last). Upsert on slug, setting `name, parent_id, position, keywords`. Children come
  from the old seed. Root keywords = today's `guess_category` word lists (so mixed-page items are placed as
  before) plus the old root keywords.
- Existing root names stay exactly as they are ("Clothing", "Beauty & Cosmetics", ...).
- `SALE_EVENTS`: the existing Daraz event is unchanged. Add the old campaigns as sale events with `starts_at` and
  `ends_at`: Black Friday, 11.11 (both ended for 2026), Dashain and Tihar (seeded as ended, pending
  2027 dates), New Year (window ending 1 Jan 2027 23:59 Kathmandu; start as in the old seed), and Clearance (Q4).
  Campaigns have `stores: []`, linked per offer by name match. The seed loop must handle an empty store
  list (skip the `insert(SaleEventStore)` when it is empty, because `values([])` fails).
- `STORES` is untouched. `e2e_seed.py` and `sample_data.py` are untouched (they write root `category_id`, still valid).

## 3. API contract (additive only)

### 3.1 Changed endpoints, backward compatible

| Endpoint                                      | Change                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                | Compatibility                                                                                                                  |
| --------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| `GET /categories`                             | returns **roots except `other`**, ordered by name as today                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | same 4 rows, same shape                                                                                                        |
| `GET /categories/stats`                       | same rows as `/categories`. Counts already group by `Product.category_id` = root, so subcategory offers count under their root automatically                                                                                                                                                                                                                                                                                                                                                                                                                                                          | same 4 rows, same shape, same order                                                                                            |
| `GET /deals`                                  | new optional params: `subcategory` (str ≤40, any DB category slug: matches `subcategory.slug` or the root's slug, so `subcategory=other` lists Other), `area` (str ≤80, `Store.area` case-insensitive), `brand` (str ≤80), `new_today` (bool: `first_seen_at` on today's Kathmandu date, reuse `KATHMANDU_TODAY`). `category` stays the 4-slug enum. `sale` now also matches products linked in `sale_event_products`, and only events that have started. With `sale` set, `ending_within_days` compares the **event's** `ends_at` (approved decision). Without it, the product's `ends_at` as today. | the enum is unchanged, so the web typecheck is unaffected. Unknown `subcategory`/`brand`/`area` gives an empty page, not a 422 |
| `DealResponse` (all endpoints that return it) | new fields `subcategory: CategoryResponse \| null`, `brand: str \| null`, `needs_review: bool`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        | `category` is still the root, so breadcrumb links keep working                                                                 |
| `GET /sale-events`                            | running = `(starts_at IS NULL OR starts_at <= now) AND ends_at > now` **and `deal_count > 0`** (Q3). Store count stays `len(stores)`                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | same shape. A seeded campaign appears only while it runs and has offers                                                        |

Already on main (do **not** port): `ending_soon` sort, `ending_within_days` (old name `ends_within_days`:
keep main's name), "never return expired offers" (`_live_conditions` already excludes `ends_at <= now`),
`sale` filter (replaces old `campaign`).

### 3.2 New endpoints (no web caller, nothing to regenerate in UI code)

- `GET /categories/tree` (`list_category_tree`): `[{slug, name, deal_count, children: [{slug, name, deal_count}]}]`.
  All 5 roots always (approved). Other childless leftover roots with no offers are hidden, which on main can't
  happen because there are none. A child is shown only when its `deal_count >= MIN_SUBCATEGORY_OFFERS`
  (`config.py`, default 10). Ordered by `position, name`.
- `GET /brands` (`list_brands`): distinct non-null brands among current deals, so `[]` for now.
- No `/campaigns` endpoint: `/sale-events` covers it. If ended or upcoming events need listing later, add
  `?include=all` then (not now).

`deals.py` file name and router stay. These go into the existing `api/deals.py` and `services/deals.py` and
`db/repositories/deals.py`, following the current pattern. No new modules.

### 3.3 Permissions

All of the above are public reads, like today's endpoints. There are no write endpoints. Categories and sale events
are changed only through the seed or SQL.

### 3.4 Errors

422 for out-of-bound params (FastAPI). Missing `other` category at ingest fails the scrape run with a clear
error (kept from QA): "category 'other' missing: run npm run seed". This goes through the existing `scrape_runs`
error path and does not stop the worker.

### 3.5 Why hide empty sale events

The header hot link is `sales[0]` and the home section lists every running event. Without the `deal_count > 0`
rule, a seeded New Year or Clearance event with no linked offers would appear as an empty sale card. That's a visible
change caused by data, which the user wants to avoid.

## 4. Worker and classifier integration

Flow stays `worker → ingest → (scrapers, db)`. Scrapers stay pure and never see DB categories.

1. `scrapers/base.py`: `ScrapedProduct.category: CategorySlug | None` (None = "classify me"). The literal keeps
   the 4 slugs.
2. `scrapers/platforms.py` `BrowserScraper.to_raw`: when the store has no category, emit `category=None` instead
   of calling `guess_category` and skipping. Remove `guess_category` and `_CATEGORY_WORDS` (their words move
   to the seed's root keywords). This follows the approved "uncertain → Other" decision, so unmatched items are
   no longer dropped (see risk R4).
3. New `ingest/classifier.py` (ported): a pure function. Input: product name, optional root slug hint,
   category nodes loaded from the DB (slug, parent, keywords). Output: `(category_id, subcategory_id | None,
needs_review)`.
   - With a root hint (adapter literal or `stores.category_id`): the root is fixed, and the subcategory is chosen by keywords among
     that root's children. If nothing matches, `subcategory_id` is NULL and `needs_review` is false (the store
     vouches for the root).
   - Without a hint: match the roots' plus children's keywords across all roots. An unsure result (no match, or a tie
     across roots) goes to `other` with `needs_review = true`. It only ever returns DB categories.
   - Keep the QA fixes: Devanagari-safe tokenizing, curly-apostrophe normalisation, multi-word and hyphenated
     keywords, clear error if `other` is missing.
4. `ingest/runner.py` `ingest()`: replace `category_ids[p.category]` with one classifier call per picked
   product (load categories once per run, through `StoreRepository`, which already owns the category lookup).
   Rows gain `subcategory_id` and `needs_review`.
5. `db/repositories/products.py`: `upsert_scraped` also writes `subcategory_id` and `needs_review` (a separate
   tuple, **not** added to `_SCRAPED_FIELDS`, so `upsert_found` and `ingest/compare.py` are untouched).
6. Sale event linking (name match only): after upsert in `ingest()`, for events that are running or upcoming
   (`ends_at > now`), insert `sale_event_products` for this store's picks whose normalised name contains the
   normalised event name (same normaliser as the classifier). `ON CONFLICT DO NOTHING`. Links are never
   deleted. They stop mattering when the event ends.
7. `registry.py` and the platform readers: unchanged except item 2. `compare.py`: unchanged.

## 5. Phases (stop after each for the user to test)

### Phase 1: Database

- Model changes in `db/models.py` (Category, Product, SaleEvent, new SaleEventProduct).
- Migration chained after `a49725bef795`: autogenerate, then hand-fix the composite FK and unique constraint, and
  check the `TEXT[]` server default.
- Seed: tree, keywords, `other`, campaigns as sale events, empty store list handled.
- Tests: `tests/db/test_models.py` (composite FK rejects a subcategory of another root, allows null), a migration
  test (upgrade head on a DB holding main-era rows: products keep `category_id`, sale event keeps
  `starts_at` NULL), a seed test (run twice gives the same counts. The 4 existing roots keep slug and name, the
  13 stores and the Daraz event are unchanged, `other` exists).
- Verify: `npm run migrate`, `alembic downgrade -1`, `npm run migrate`, `npm run seed` twice, `npm run test`.
  `alembic check` is clean.
- User test: open the app. It looks and behaves exactly as before.

### Phase 2: API

- `api/deals.py`, `services/deals.py`, `db/repositories/deals.py`, `config.py` (`MIN_SUBCATEGORY_OFFERS`).
- `npm run gen-types` (the only web change). `npm run typecheck:web` and `lint:web` must pass with no
  edits to `apps/web/src` outside `generated/`.
- Tests in `tests/api/test_deals.py`: `/categories` and `/categories/stats` still return exactly the 4 roots
  in the old shape. A subcategory offer counts under its root. Each new filter: `subcategory` (child and
  `other`), `area`, `brand`, `new_today`. `sale` via store link and via product link. `ending_within_days`
  with `sale` uses the event end. A not-started event is not running. An expired offer is never returned.
  `/sale-events` hides empty and not-started events. `/categories/tree` threshold, with all 5 roots shown.
  `/brands` is empty. 422 on out-of-bound params.
- User test: the UI is unchanged. Try the new params with curl or the `/docs` page.

### Phase 3: Worker

- `scrapers/base.py`, `scrapers/platforms.py`, `ingest/classifier.py` (new), `ingest/runner.py`,
  `db/repositories/products.py`, `db/repositories/stores.py` (load category nodes).
- Tests: `tests/ingest/test_classifier.py` (ported, plus the hint cases), `tests/ingest/test_runner.py` (subcategory
  set, unsure goes to Other with needs_review, missing `other` gives an error run, sale event name-link inserted and
  idempotent), `tests/scrapers/test_platforms.py` (the mixed page no longer skips; fix the existing assertions
  that relied on skipping or `guess_category`).
- Verify: full `lint`, `typecheck`, `test`. `npm run scrape -- daraz-12-12` locally, then check
  `needs_review` counts in SQL.
- Update `docs/architecture.md` sections "Data model", "API", "Scrapers" (lines ~56-100) and the roadmap.

## 6. Port vs rewrite (confirm each against the old branch)

| Old branch file                                                                    | Verdict                                                                                                                         |
| ---------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| `ingest/classifier.py`                                                             | **Port**, then adapt: add the root-hint mode and return `(root, sub, needs_review)` instead of a leaf id                        |
| `tests/ingest/test_classifier.py` (the classifier tests, including QA regressions) | **Port**, then adjust to the new return shape                                                                                   |
| seed category tree, keywords, campaign data                                        | **Port the data only.** Rewrite the code into main's `seed.py` (Fashion becomes `clothing`; campaigns go into `SALE_EVENTS`)    |
| old migration                                                                      | **Rewrite** (different head, different shape: `subcategory_id` instead of leaf `category_id`, no `campaigns`/`offer_campaigns`) |
| `models.py` changes                                                                | **Rewrite** (partial overlap: Category columns can be copied as-is)                                                             |
| campaign repository, service and API code, `/campaigns`                            | **Drop.** Use the SaleEvent extensions instead                                                                                  |
| `/deals` filter code (area, brand, new_today)                                      | **Port the predicates** into main's `DealRepository.list_deals`. Category and campaign filter code: rewrite                     |
| category tree endpoint and threshold                                               | **Port the logic**, re-targeted: child counts by `subcategory_id`                                                               |
| ending_soon, expired exclusion, ends_within_days                                   | **Drop** (already on main)                                                                                                      |
| ingest/runner changes                                                              | **Rewrite** against main's top-10 `_pick` runner                                                                                |
| old web changes                                                                    | **Drop entirely** (UI frozen)                                                                                                   |
| API tests                                                                          | **Port the cases that still apply.** Rewrite fixtures for main's models (is_pick, store platform, sale events)                  |

## 7. Risks

- R1: Keeping `category` as the 4-slug enum means Other can't be filtered through `category=`, only through
  `subcategory=other`. That's intended so the web stays the same.
- R2: A subcategory slug from the old seed may collide with a root slug (for example a Fashion child called
  `clothing`). Slugs are unique, so rename the child (for example `apparel`) before seeding.
- R3: `ending_within_days` with `sale` changes meaning (event end, not product end). The web's "ending in 3 days"
  chip combined with a sale will return different results. It's arguably more correct, since browser-read offers have no
  `ends_at`, but it is a behaviour change.
- R4: Mixed sale pages (Daraz 12.12) now keep unmatched items as Other, and those can take top-10 slots that
  used to go to recognisable items. Mitigation if it's unwanted: skip `needs_review` items in `_pick` only for
  stores without a category (a one-line change).
- R5: The token classifier may place some names differently from the old regex prefix matching (for example
  "shoes" vs keyword "shoe"). Port the plural handling from the old classifier, or include plurals in keywords.
  The phase 3 scrape check catches this.
- R6: Name-matching links ("Clearance", "New Year") can link offers wrongly. It's accepted (approved) and only
  takes effect while an event is running.
- R7: Seeded campaign events appear in the existing "Sales running now" UI and the header hot link while running
  with offers. This is data-driven and uses no new UI, but the user will see new sale names there.
- R8: `pytest` downgrades the test DB to base. The new `downgrade()` must work, or the test suite breaks.

## 8. Open questions (each has a default the work can proceed with)

1. Should the Fashion root be renamed? Default: **no**. Keep slug `clothing` and name "Clothing", since the name
   shows in pills, footer and breadcrumbs.
2. Should "Other" show on the existing UI (pill, tab, footer)? Default: **no**. Keep it out of `/categories`
   and `/categories/stats` and show it only in `/categories/tree`, because a fifth pill is a visible change.
3. Should `/sale-events` hide running events with 0 offers? Default: **yes**. Otherwise a seeded campaign with
   no linked offers becomes an empty card and can take the header hot link.
4. What dates should Clearance have (it has no natural end)? Default: `starts_at` NULL and `ends_at` 2027-12-31 23:59
   Kathmandu, refreshed in the seed yearly. With Q3 it shows only when offers are linked.
