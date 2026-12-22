# 07 - QA report: category restructure (phases 1-3)

Branch `feature/categories-on-redesign`. Phases 1-2 committed in `67b4d7d`; phase 3 (worker) was uncommitted in the working tree. Probes run against `sahi_deal_test` only. No application code was changed; no e2e was run.

## Verdict: FAIL

12 probe cases fail. They reproduce 6 distinct bugs (1 High, 5 Medium/Low groups) plus 2 Low findings that are vocabulary issues. Two open product decisions are recorded as findings, not bugs.

## Tests added

| File                                                  | Change                                                                                            | Cases                    | Result                                   |
| ----------------------------------------------------- | ------------------------------------------------------------------------------------------------- | ------------------------ | ---------------------------------------- |
| `apps/api/tests/api/test_deals.py`                    | appended "QA probes" section (17 cases)                                                           | 17                       | 14 pass, 3 FAIL                          |
| `apps/api/tests/ingest/test_classifier.py`            | appended "QA probes" section (22 new cases, plus the 6 original QA cases in the file, which pass) | 28 in the `qa` selection | 16 new pass, 6 new FAIL, 6 original pass |
| `apps/api/tests/ingest/test_category_probes.py` (new) | compare pass, blank sale name, seed reparent, open decisions a and b                              | 7                        | 4 pass, 3 FAIL                           |

Totals for the probe selection (`-k "qa or open_decision"`): 52 collected, 40 pass, 12 FAIL.

Full API suite (`uv run --directory apps/api python -m pytest`, test DB only): the only failures are the 12 probe cases above and the known pre-existing `tests/ingest/test_compare.py::test_a_pick_found_in_another_shop_is_grouped_and_compared` (4 != 1, fails on untouched main).

Lint: `ruff check` and `ruff format --check` pass on the three files above. Formatting was applied only to these files; the edit to `test_deals.py` is additions only.

## Case table

REQ ids refer to the business rules in the coordinator brief (R-tree = category tree, R-sale = sale events, R-filter = combinable filters, R-class = classifier, R-scrape = re-scrape, R-mig = migration/seed).

| Case id (test)                                                                              | REQ                      | Steps                                                                                                         | Expected                                  | Actual                         | Status                 |
| ------------------------------------------------------------------------------------------- | ------------------------ | ------------------------------------------------------------------------------------------------------------- | ----------------------------------------- | ------------------------------ | ---------------------- |
| `test_qa_eleven_offers_show_the_subcategory_and_the_parent_counts_all`                      | R-tree                   | 11 offers in child; read tree                                                                                 | child shown, parent counts 12             | as expected                    | PASS                   |
| `test_qa_tree_offer_counts_equal_the_listing_totals`                                        | R-tree, R-filter         | 10 child offers + 1 loose; compare tree counts with `/deals` totals                                           | 11 and 10                                 | 11 and 10                      | PASS                   |
| `test_qa_leftover_sale_event_root_is_not_listed_in_categories_or_stats`                     | R-tree, R-mig            | add root `black-friday` (as the migration leaves a hand-added one); GET `/categories` and `/categories/stats` | only the 4 roots                          | `black-friday` listed in both  | FAIL (bug 1)           |
| `test_qa_other_offer_detail_names_a_category_the_filters_accept`                            | R-filter, design 1.1     | product in `other`; GET `/deals/{id}`                                                                         | `category.slug` in the 4-slug enum        | `other`                        | FAIL (bug 2)           |
| `test_qa_other_is_not_accepted_as_a_category_filter`                                        | R-tree                   | `/deals?category=other`; `/brands?category=other`                                                             | 422; 200                                  | as expected                    | PASS                   |
| `test_qa_paging_bounds_are_422` (4 params)                                                  | R-filter                 | page_size 0 and 101; page 0 and 1001                                                                          | 422                                       | as expected                    | PASS                   |
| `test_qa_page_past_the_last_is_empty_with_the_total`                                        | R-filter                 | 3 offers, page 50 size 2                                                                                      | items [], total 3                         | as expected                    | PASS                   |
| `test_qa_sale_starting_exactly_now_is_running_and_ending_exactly_now_is_not`                | R-sale                   | starts_at = now; ends_at = now                                                                                | listed; not listed                        | as expected                    | PASS                   |
| `test_qa_offer_ending_exactly_now_is_expired`                                               | R-sale (expiry)          | offer with ends_at = now                                                                                      | not returned                              | as expected                    | PASS                   |
| `test_qa_ending_within_days_includes_an_offer_ending_exactly_at_the_limit`                  | R-filter                 | ends in 72h, ending_within_days=3                                                                             | included                                  | as expected                    | PASS                   |
| `test_qa_closed_store_offers_never_match_a_sale_or_count_in_sale_events`                    | R-sale, R-filter         | closed store in a sale                                                                                        | no offers, no event                       | as expected                    | PASS                   |
| `test_qa_upcoming_store_sale_is_neither_listed_nor_filterable`                              | R-sale                   | store sale with starts_at in 1 day                                                                            | not listed, filter empty                  | as expected                    | PASS                   |
| `test_qa_combined_filters_paginate_to_one_consistent_set`                                   | R-filter                 | subcategory + brand + sale + price_asc, page size 2, 3 pages                                                  | total 5, union = all 5, order kept        | as expected                    | PASS                   |
| `test_qa_new_today_excludes_offers_first_seen_before_kathmandu_midnight`                    | R-filter (spec conflict) | first_seen = Kathmandu midnight minus 1 minute; `new_today=true`                                              | excluded (design: Kathmandu date)         | included (rolling 24h)         | FAIL (bug 7, decision) |
| `test_qa_real_vocabulary_places_clear_names` (7 params)                                     | R-class                  | names with the seed's own keywords                                                                            | correct root and child                    | as expected                    | PASS                   |
| `test_qa_plurals_and_hyphenated_compounds_are_placed` (3 FAIL)                              | R-class                  | "Laptops", "Wireless Chargers", "Bluetooth-Speaker"                                                           | electronics                               | other, flagged                 | FAIL (bugs 5, 6)       |
| `test_qa_tv_with_a_brand_is_not_left_unsure`                                                | R-class                  | "Samsung TV 55 inch"                                                                                          | electronics / appliances                  | electronics, sub NULL, flagged | FAIL (bug 8)           |
| `test_qa_broad_root_keywords_do_not_send_a_clear_item_to_other` (2 FAIL)                    | R-class                  | "Top Perfume", "Iron Man T-Shirt"                                                                             | beauty; clothing                          | other, flagged                 | FAIL (bug 8)           |
| `test_qa_hyphen_t_shirt_and_plain_shirt_both_place_clothing`                                | R-class                  | "Men T-Shirt", "Men T Shirt"                                                                                  | clothing                                  | as expected                    | PASS                   |
| `test_qa_devanagari_word_with_matra_and_chandrabindu_matches`                               | R-class                  | Devanagari keyword and name                                                                                   | matched                                   | as expected                    | PASS                   |
| `test_qa_blank_or_punctuation_only_names_go_to_other_flagged` (5 params)                    | R-class                  | "", spaces, "!!!", "—", "(-_-)"                                                                               | other, flagged                            | as expected                    | PASS                   |
| `test_qa_sql_and_regex_characters_in_a_name_are_inert`                                      | R-class                  | SQL, regex and punctuation in names                                                                           | no error, same result                     | as expected                    | PASS                   |
| `test_qa_result_ids_always_come_from_the_seed_tree`                                         | R-class, R-tree          | 6 names; check parent of result                                                                               | root has no parent; sub under root        | as expected                    | PASS                   |
| existing `test_qa_*` (6 in test_classifier.py)                                              | R-class                  | original old-branch QA probes                                                                                 | pass                                      | pass                           | PASS                   |
| `test_qa_compare_pass_does_not_overwrite_another_shops_confident_classification`            | R-scrape                 | confident row (clothing/shoes) in shop B; compare pass upserts it with electronics                            | row keeps clothing/shoes                  | electronics, sub NULL          | FAIL (bug 3)           |
| `test_qa_compare_category_change_clears_subcategory_without_a_fk_error`                     | R-scrape, composite FK   | compare upsert with a different root                                                                          | sub NULL, no FK error                     | as expected                    | PASS                   |
| `test_qa_blank_sale_event_name_links_no_offers`                                             | R-sale                   | event with name "", ingest one offer                                                                          | 0 links                                   | 1 link                         | FAIL (bug 4)           |
| `test_qa_name_link_is_a_substring_match_so_renew_year_links_to_new_year`                    | R-sale                   | "New Year" vs "Renew Year Blender"                                                                            | documents looseness (accepted, R6)        | linked                         | PASS (documented)      |
| `test_qa_seed_does_not_reparent_an_existing_root_that_holds_offers`                         | R-mig                    | hand-added root `shoes` with an offer; run seed                                                               | root stays a root                         | parent set to clothing         | FAIL (bug 9)           |
| `test_open_decision_a_unique_root_without_a_child_keeps_root_flagged`                       | open decision (a)        | unhinted "Plain Shirt"                                                                                        | clothing, sub NULL, flagged (current)     | as recorded                    | PASS (documented)      |
| `test_open_decision_b_hinted_store_without_a_child_is_not_flagged`                          | open decision (b)        | hinted clothing, "Plain Shirt"                                                                                | clothing, sub NULL, not flagged (current) | as recorded                    | PASS (documented)      |
| existing `test_seed_is_idempotent`, migration round trip, `migrated_db` base/head/base/head | R-mig                    | run through the suite                                                                                         | pass                                      | pass                           | PASS                   |

## Bugs (ordered by severity)

### 1. High: `/categories` and `/categories/stats` list the leftover sale-event root

- Repro: a DB where the migration ran on a hand-added "Black Friday" category. The migration keeps the old row (`parent_id` NULL, slug `black-friday`) and only moves its products to `other`. Call `GET /categories` or `GET /categories/stats`.
- Expected: only the 4 roots (`beauty`, `clothing`, `electronics`, `food`), same as main. Per design 3.1 and the UI freeze, no extra pill, tab or footer link.
- Actual: `black-friday` is listed. The web footer and category pills would show a new "Black Friday" entry after `npm run migrate`.
- Likely location: `apps/api/src/sahi_deal/db/repositories/deals.py:111` (`_SHOWN_ROOTS`, used at lines 288 and 314). The tree endpoint already hides childless non-fixed roots (`services/deals.py:36` `_FIXED_ROOTS`, line 171); the same rule is missing from the two endpoints. Recommendation: use the same fixed-roots rule (or the same childless-and-empty test) in the repository, rather than deleting the old row, because downgrade relies on it.
- Test: `tests/api/test_deals.py::test_qa_leftover_sale_event_root_is_not_listed_in_categories_or_stats`.

### 2. Medium: a product in `other` returns `category.slug = "other"` in `DealResponse`

- Repro: any offer whose `category_id` is `other` (classifier fallback, or migrated sale-event products); `GET /deals/{id}`.
- Expected: design 1.1 says `DealResponse.category` must be a slug the `/deals?category=` filter understands (the 4-slug enum). Per 1.1 the breadcrumb "See all X offers" and the compare header build `/deals?category=${slug}`.
- Actual: `other`. `/deals?category=other` is a 422 (verified by `test_qa_other_is_not_accepted_as_a_category_filter`), so the link from an Other offer's detail page is broken.
- Likely location: `apps/api/src/sahi_deal/api/deals.py:93` (`DealResponse.category`) built from `Product.category`; the design has no answer for Other offers. Decision needed: return the root of the offer's subcategory (none for Other) or document that the web must use `subcategory=other` for Other offers. Given the UI freeze, the API should return a slug the enum accepts.
- Test: `tests/api/test_deals.py::test_qa_other_offer_detail_names_a_category_the_filters_accept`.

### 3. Medium: the compare pass overwrites another shop's confident classification

- Repro: shop B has a product classified clothing/shoes with `needs_review=false` (e.g. after its own scrape). The compare pass finds the same item and calls `upsert_found(shop_b, {category_id: <anchor pick root>})` with electronics.
- Expected: the confident row keeps its category and subcategory (the rule "re-scrapes keep confident rows and manual fixes"). The same applies to a manual fix.
- Actual: category becomes electronics and `subcategory_id` is cleared. A manual fix made in SQL is also overwritten by any compare run.
- Likely location: `apps/api/src/sahi_deal/db/repositories/products.py:69` (`upsert_found` SET includes `category_id` via `_SCRAPED_FIELDS`), called from `apps/api/src/sahi_deal/ingest/compare.py:73-77`, which passes the anchor's root, not the shop's classification. Recommendation: in `upsert_found`, keep `category_id`/`subcategory_id` on conflict when `needs_review` is false, as `upsert_scraped` does.
- Test: `tests/ingest/test_category_probes.py::test_qa_compare_pass_does_not_overwrite_another_shops_confident_classification`.

### 4. Medium (low likelihood): the seed silently re-parents a hand-added root with a child's slug

- Repro: a root category `shoes` (hand-added, holding offers), then `npm run seed`. The seed's `_upsert_categories` upserts child `shoes` under `clothing` by slug, so the existing row now has `parent_id` set. Its offers point at a child row and are no longer in any root.
- Expected: the seed does not change a row that holds offers. It should refuse with a clear error, or the child slug should be renamed (design R2 says rename, e.g. `apparel`).
- Actual: silent re-parent. Nothing in the migration or seed guards it.
- Likely location: `apps/api/src/sahi_deal/db/seed.py:448` (`set_` includes `parent_id`). Also `seed.py:` `_upsert_categories` upsert on slug.
- Test: `tests/ingest/test_category_probes.py::test_qa_seed_does_not_reparent_an_existing_root_that_holds_offers`.

### 5. Medium: hyphens stay inside a token, so compounds never match

- Repro: classify "Bluetooth-Speaker" with the seed. Expected electronics (keywords `bluetooth` and `speaker`). Actual: Other, flagged.
- Likely location: `apps/api/src/sahi_deal/ingest/classifier.py:11` (`_TOKEN` includes `\-`). Keyword side uses the same `_padded`, so splitting on hyphens is consistent: "t-shirt" becomes the phrase "t shirt" on both sides.
- Test: `tests/ingest/test_classifier.py::test_qa_plurals_and_hyphenated_compounds_are_placed[Bluetooth-Speaker-electronics]`.

### 6. Medium: plurals never match (design R5 not implemented)

- Repro: "Laptops", "Wireless Chargers" (keyword is `charger`). Actual: Other, flagged. Design R5 says port the old plural handling or put plurals in the keywords; neither is done in `classifier.py` or the seed.
- Likely location: `apps/api/src/sahi_deal/ingest/classifier.py:24` (`_padded`), and seed keywords in `apps/api/src/sahi_deal/db/seed.py`.
- Tests: the Laptops and Wireless Chargers cases of `test_qa_plurals_and_hyphenated_compounds_are_placed`.

### 7. Low, decision needed: `new_today` is a rolling 24h window, not the Kathmandu day

- Design 3.1 says `new_today` is `first_seen_at` on today's Kathmandu date (reuse `KATHMANDU_TODAY`). Code: `first_seen_at > now() - 1 day`.
- Repro: an offer first seen at 23:59 Kathmandu yesterday, queried after 00:00 today: included.
- Likely location: `apps/api/src/sahi_deal/db/repositories/deals.py:196`.
- Recommendation: the user chooses. The design says Kathmandu day; the brief says "24h boundary". Pick one and align the other.
- Test: `tests/api/test_deals.py::test_qa_new_today_excludes_offers_first_seen_before_kathmandu_midnight`.

### 8. Low: vocabulary gaps and broad keywords misplace clear items

- "Samsung TV 55 inch": the `samsung` keyword in the mobiles child ties with `tv` in appliances, so the sub is NULL and the row is flagged. Likely location: `apps/api/src/sahi_deal/db/seed.py:122` and `:125`.
- "Top Perfume" and "Iron Man T-Shirt": the generic root keywords `top` (clothing, seed.py clothing root list) and `iron` (electronics root list) tie with the real root and send the item to Other. Recommendation: drop `top` and `iron` from the root keywords, or make root keywords weaker than child keywords.
- Tests: `test_qa_tv_with_a_brand_is_not_left_unsure`, `test_qa_broad_root_keywords_do_not_send_a_clear_item_to_other`.

### 9. Low: a blank sale-event name links every offer of the store

- Repro: a `sale_events` row with `name = ''`, then a scrape. `strpos(x, '')` is 1, so every active offer is linked.
- Expected: no links for a blank name. Seeds never create one, but nothing blocks it (no CHECK on `sale_events.name`).
- Likely location: `apps/api/src/sahi_deal/db/repositories/products.py:152` (`link_sale_events`). Fix: filter `SaleEvent.name <> ''`, or add a CHECK.
- Test: `tests/ingest/test_category_probes.py::test_qa_blank_sale_event_name_links_no_offers`.

## Open product decisions (not bugs; current behaviour recorded by passing tests)

- (a) Unhinted offer whose root is unique but no subcategory wins: kept at the root, `subcategory_id` NULL, `needs_review=true`. The original brief said "unsure -> plain Other". Recommendation: keep the root (it is more accurate than Other) and leave `needs_review=true` so a keyword change reaches it on re-scrape. Test: `test_open_decision_a_unique_root_without_a_child_keeps_root_flagged`.
- (b) Hinted store with no clear child: subcategory NULL, `needs_review=false`, so it is never reclassified on re-scrape. Recommendation: set `needs_review=true` in that case, so a future keyword addition reclassifies those rows. The cost is more rows in the review count. Test: `test_open_decision_b_hinted_store_without_a_child_is_not_flagged`.

## Other observations (no test, or documented by a passing test)

- `link_sale_events` links only running events; design step 6 says running or upcoming. No visible effect (the `sale` filter needs a started event, and the next scrape after the start links). Deviation, low.
- Name match is a substring: "New Year" links "Renew Year Blender" (test documents it). Accepted per R6.
- Re-scrape keeps a manual fix only when `needs_review` is false. A manual fix that leaves the flag true is overwritten on the next scrape. Recommend a documented convention: a manual fix clears `needs_review`.
- Nothing in the DB stops `products.category_id` (or `stores.category_id`) pointing at a child row. The composite FK only covers `subcategory_id`. The classifier only returns roots, so this is latent.
- Migration downgrade moves every `other` product linked to a campaign back to that campaign, including ones the classifier placed in `other` after the upgrade (old-branch observation, unchanged).
- Classifier error text says "run the category migration"; design 3.4 says "run npm run seed". Minor.

## Not covered

- Migration edge cases beyond the existing round trip: a sale-event category with no products (path is simple: the event is created with `ends_at = now()` and no links), and downgrade with unusual data. The existing round-trip test and the `migrated_db` base/head/base/head cycle pass.
- Concurrency: none tested.
- e2e (Playwright) not run, per instruction. The web was not touched.
- The pre-existing `test_compare.py::test_a_pick_found_in_another_shop_is_grouped_and_compared` failure was left alone; it fails on untouched main.

## Fix round 1

Fixed (each has a passing probe or test):

- `/categories` and `/categories/stats` list only the four fixed roots; leftover hand-added roots stay hidden.
- An offer in `other` shows its store's own top-level category in `DealResponse.category` (fallback: Clothing when the store has none), so the "See all" link works.
- The compare pass (`upsert_found`) keeps confident and manual classifications; it replaces the category only on a row flagged `needs_review`, and clears the subcategory when the root changes.
- The seed does not re-parent an existing root that holds offers; the new child gets a prefixed slug (e.g. `clothing-shoes`) and a warning is logged.
- Hyphens split words and plurals fold, in names and keywords alike.
- `new_today` means first seen since Kathmandu midnight.
- Keyword vocabulary: `top`, `iron` and `samsung` removed from the shared keywords ("Samsung TV 55 inch", "Top Perfume", "Iron Man T-Shirt" classify).
- A blank sale-event name links nothing; name matching is whole-word; keyword sets are computed once per ingest run.
- `ScrapedProduct.name` has max length 500; an over-long name fails validation and the card is skipped (the run does not fail).
- A hinted store with no winning subcategory gets subcategory NULL and `needs_review` TRUE; `upsert_scraped` also overwrites rows whose `subcategory_id` is NULL, so later keyword improvements reach existing offers.
- Lint and type fixes: shared test builders moved to `tests/ingest/helpers.py`; classifier typing.
