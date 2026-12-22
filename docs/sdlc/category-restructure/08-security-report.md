# Security review: categories on the redesigned main

Static review of branch `feature/categories-on-redesign` (Phases 1-2 in `67b4d7d`, Phase 3 uncommitted) by the security-reviewer agent. Nothing was run, the DB was not touched, no `.env` was read. Saved by the orchestrator because the reviewer cannot write files.

**Verdict: PASS.** No critical, high or medium issues. Four low findings (three carried over from the earlier branch, one new) and two informational notes. Nothing blocks a merge.

## Verified by reading the code

- **SQL injection: none.** Deal, brand and category queries use SQLAlchemy Core with bound parameters. `area` and `brand` use `lower(col) = lower(:v)` (so `%` and `_` are literal). `link_sale_events` uses `strpos`, not LIKE. Migration raw SQL is static; its values come from hardcoded constants and are bound. Seed has no f-string SQL.
- **Bounds.** Slugs `^[a-z0-9-]+$` max 40; `area`, `brand`, `sale` max 80; `page` max 1000; `page_size` max 100 (OFFSET at most 100k); `ending_within_days` 1 to 30. Unknown subcategory slug returns an empty page.
- **No leakage.** Public models expose only slug, name and offer_count for categories, and `subcategory` and `brand` on deals. `needs_review`, `keywords`, `parent_id` and `position` appear in no response model or in the generated `schema.ts`. `/categories` and `/categories/stats` hide `other` and subcategories; `/categories/tree` returns `other` intentionally.
- **Web untouched.** `git diff ee52fbe HEAD --stat -- apps/web` lists only the generated `openapi.json` and `schema.ts`, additive only.
- **Worker.** The classifier builds no regex from DB keywords (one fixed `_TOKEN` class with `+`, no nested quantifiers, so no ReDoS) and every id it returns comes from the nodes it was given. `upsert_scraped` writes the three category columns together under a CASE on the old row's `needs_review`, so category and subcategory stay consistent and scraped data cannot overwrite confident or manual classifications. The composite FK uses MATCH SIMPLE, so a NULL subcategory passes. `upsert_found` nulls `subcategory_id` when the root changes. Removing `guess_category` touched no URL handling.
- **Migration b7d2f4a6c8e0.** Upgrade is additive and moves only products off hand-added categories matching a sale-event slug or name (roots excluded). The downgrade drops only what the migration created and deletes only subcategory rows (and `other` only if unreferenced).

## Findings

- **L-1 (carried over) No rate limiting or caching on aggregate endpoints.** `/categories/tree`, `/brands`, `/categories/stats` and `/deals` (count plus OFFSET) are public and uncached. `/sale-events` runs 2 queries per running event. `_in_sale` ORs `store_id IN (...)` with `id IN (...)` (`repositories/deals.py` ~100), which blocks index use. Fine at the current catalogue size. Fix: proxy rate limit, short TTL cache for tree, brands and sale-events; UNION or EXISTS if the catalogue grows.
- **L-2 (carried over, partly resolved) Brand and area are unvalidated free text.** API side is safe. Nothing sets `brand` yet, so `/brands` is empty; once ingest fills it from scraped text it becomes an unbounded list of store-controlled strings. Cap length, normalise or allow-list, and LIMIT then. No functional index on `lower(brand)` or `lower(area)`.
- **L-3 (carried over) A store can attach offers to a sale by putting the event name in a product name.** `link_sale_events` (`repositories/products.py` ~141) is a substring match: "11.11" matches inside "211.11 cm", "Clearance" matches any name containing it. This can inflate a sale's deal count and top offers. Bounded cost; event names are seed-controlled. Fix: whole-word match using the classifier's padded-token approach; optionally a per-store cap or trusted-store flag.
- **L-4 (new) Unbounded product-name length reaches the classifier.** `ScrapedProduct.name` has only `min_length=1`. Cost is linear (CPU and memory nuisance, not ReDoS). Fix: add `max_length` (for example 500) and precompute padded keyword sets once per ingest run.

## Informational

- **I-1 Pre-existing products never get a subcategory.** The migration docstring says the next scrape fills them in, but the `upsert_scraped` CASE only overwrites rows with `needs_review = true`. Existing rows have `needs_review = false` and NULL subcategory, so they stay NULL; the same CASE freezes a classification after a rename. Fix: also overwrite when `subcategory_id IS NULL`, or backfill in the migration. (Same cause as the open "hinted store" product decision.)
- **I-2 Downgrade edge cases.** Step 1 moves back every `other` product linked to an event with a same-slug category row (including ones classified as `other` after the upgrade), and the downgrade deletes any store-less sale event with a seeded slug, even a hand-added one. Acceptable for a rollback path.

## Not checked

Test runs and a live upgrade/downgrade round trip; the rest of `seed.py` beyond SQL and f-strings; non-platform scraper adapters; dependency audit; git history for secrets; headers, CORS and auth items from the baseline (H-1, M-1 to M-5, L-1 to L-6, unchanged by this work); EXPLAIN plans (inferred from query shape, not measured).
