# 09 - UI plan: categories, filters and home sections in the existing design

Date: 2026-12-22. Status: plan only, waiting on the open questions in section 9.

**Rule for every task:** logo, favicon, colours, fonts, theme and the look of existing pages and components stay as
they are. `globals.css`, `logo.tsx` and `public/` are not touched. New pieces copy class strings already in the app.
No new dependency, route, token or API change.

## 1. Requirements

| ID    | Requirement                                             | Accepted when                                                                                                                                               |
| ----- | ------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| REQ-1 | Top-level categories are reachable from the header      | On a phone and at 1280px and wider, the Main nav has one link per `GET /categories` row, each opening `/deals?category=<slug>`                              |
| REQ-2 | A category page offers its subcategories as chips       | With `?category=X`, the children in `/categories/tree` show as chips with counts. A click filters and the URL holds `subcategory`. No children means no row |
| REQ-3 | All filter state is in the URL                          | Price, discount, brand, shop, location, days left, subcategory and new-today survive reload and "Load more", and each has a removable chip                  |
| REQ-4 | Home shows the running campaign, then three offer lists | "Sales running now", "Ending soon", "Biggest discounts", "New today" appear in that order, each only when it has offers                                     |
| REQ-5 | Small subcategories are hidden                          | The web shows exactly what the tree returns; the threshold stays in the API (`MIN_SUBCATEGORY_OFFERS`, default 10)                                          |
| REQ-6 | Loading, empty and error states; usable on a phone      | See the state table in section 5. No sideways page scroll at 375px                                                                                          |

Out of scope: an "Other" pill (already decided: hidden), subcategories in the header or home explorer, multi-select brand,
filling in brand or area data.

## 2. What already exists

| Wanted                     | Already there                                                                                                             | Missing                                                                                 |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| Categories in the header   | `site-header.tsx` has Offers, Compare, Sales (with count), Saved. Categories are only in the footer and the home explorer | Category links. A code comment says they were left out on purpose (question 1)          |
| Categories on home         | `category-explorer.tsx`: tab per category, counts, offers, "See all"                                                      | Nothing                                                                                 |
| Hero pills "People search" | `hero.tsx`: popular searches, or category names when nobody has searched                                                  | Nothing. These are searches, not category navigation                                    |
| Category page              | `/deals?category=` with category pills and counts                                                                         | The title still says "All deals" when a category is picked                              |
| Subcategory chips          | -                                                                                                                         | All of it                                                                               |
| Price, discount, shop      | `deal-filters.tsx`, in the URL                                                                                            | Nothing                                                                                 |
| Days left                  | Checkbox "In 3 days or less" (`ending_within_days=3`), exactly as in the design                                           | Nothing                                                                                 |
| Brand, location            | -                                                                                                                         | Both. The API supports both                                                             |
| Campaign banner            | `sales-running.tsx`: full-width dark band with sale name, days left, counts, top 3 offers. Also the header "Sales" link   | Nothing. It is hidden when no sale is running                                           |
| Ending soon                | `EndingSoon` in `sections.tsx`: a sideways rail                                                                           | Nothing                                                                                 |
| Biggest discounts          | Hero receipt "Today's biggest cuts" (5 offers) and the swing tag                                                          | A browsable list with a "see all" link (question 3)                                     |
| New today                  | `/deals` has a "Just added" washing line, which is newest, not today                                                      | A home rail and the `new_today` URL param                                               |
| Hide small subcategories   | API tree                                                                                                                  | Nothing                                                                                 |
| Loading, error, empty      | `(site)/loading.tsx`, `deals/loading.tsx`, `(site)/error.tsx`, dashed empty boxes                                         | An ended sale's URL shows "Try removing one" with nothing to remove                     |
| Phone layout               | Pills scroll sideways, grids collapse                                                                                     | All filters sit above the results, so a phone user scrolls past them first (question 2) |

### Data facts that affect what you will see

- **Brand filter:** the brands list is empty until brands are filled in, so it will not appear yet.
- **Location filter:** in the seed, only the (inactive) demo store has an area. Every real store has none, so it will not appear yet.
- **Campaign band:** the Daraz 12.12 sale ended on 20 Dec and New Year starts on 25 Dec, and only shows if offer names match it. The band
  can be correctly absent today.
- **Ending soon:** few scraped offers have an end date, so this rail may be short or absent.

## 3. What the design files show

- `Main.dc.html` and `Deals.dc.html` headers: category links (Clothing, Food, Electronics, Beauty & Cosmetics) as `navlink` pills.
  This is the reference for REQ-1. The live header otherwise stays as it is.
- `Deals.dc.html`: pill row, sidebar order (Shop, Price, Discount, Ending), removable chips, dashed empty box. All built. The
  Ending filter is the single 3-day checkbox, so we keep it.
- `Main.dc.html`: "Ending soon" and "Sales running now". Both built.
- Not in any board: subcategory chips, brand, location, "Biggest discounts" and "New today" sections, phone filters. These reuse the
  nearest existing piece (section 4).

## 4. Changes

### 4.1 URL to API

All names match the API. Existing: `q, category, store (repeatable), min_price, max_price, min_discount, ending_within_days, sale, sort, page`.

| New URL param | API param     | Set by                     | Parsing (a bad value must never cause a 422) | Removed by                                 |
| ------------- | ------------- | -------------------------- | -------------------------------------------- | ------------------------------------------ |
| `subcategory` | `subcategory` | chip row                   | must match `^[a-z0-9-]{1,40}$`, else ignored | "All ..." chip, active chip, category pill |
| `brand`       | `brand`       | Brand select               | trimmed, cut to 80                           | active chip, Clear all, category change    |
| `area`        | `area`        | Location select            | trimmed, cut to 80                           | active chip, Clear all                     |
| `new_today`   | `new_today`   | "See all" on the home rail | only `true` counts                           | active chip, Clear all                     |

### 4.2 Files

**`apps/web/src/lib/deals.ts`**: add `getCategoryTree()` and `getBrands(category?: string)`, same shape as `getCategoryStats`
(`"use cache"`, `cacheLife(dealCache)`).

**`apps/web/src/app/(site)/deals/page.tsx`**

- Parse the four params; add them to `query`, `base` and `active`. "Load more" and chip links then keep them with no extra work.
- Add the tree and `getBrands(subcategory ?? category)` to the existing `Promise.all` (`/brands` accepts a subcategory slug).
- Chip row: a second `<nav>` in the forest strip under the category pills, same container classes. Entries: "All {category}" with the
  root's `offer_count`, then the children. Shown only when a category is picked and has children.
  The pill markup now has a second use, so move it to a small local `Pill` in this file with its classes unchanged.
- Label the new nav `Types of {category}`, not "Subcategory": Playwright matches "Category" as a substring.
- Category pills also clear `subcategory` and `brand`. Subcategory chips also clear `brand`.
- Always give a set `subcategory` an active chip (tree name, else the slug, as shops do), so an old link to a now-hidden one can be undone.
- `title`: sale name, else search, else subcategory name, else category name, else "All deals". Same `<h1>`, names from the API.
- Search form: add a hidden `subcategory` next to the hidden `category`.
- A `sale` that is no longer running gets a removable "Ended sale" chip instead of none.

**`apps/web/src/components/deals/deal-filters.tsx`**

- New prop `brands: string[]`. Areas come from the `stores` prop it already has (distinct, non-null).
- Brand and Location go after Ending, so existing filters do not move. One local `PickSelect` serves both: the file's `legend` style plus
  the `SortSelect` select classes at full width. First option "Any brand" / "Any location". Like the discount radios, uncontrolled
  and keyed by the URL value.
- Hide a select with no options. Add a picked value missing from the list as an option, so the select never contradicts the URL.
- "Clear all" also removes `brand`, `area`, `new_today`.
- Phone toggle (question 2): below `lg`, the fieldsets are hidden until a "Show filters" / "Hide filters" button is pressed
  (`aria-expanded`, `aria-controls`, same classes as "Clear all"). At `lg` and wider nothing changes. Open/closed is component state;
  it is not a filter.

**`apps/web/src/components/home/sections.tsx`**: turn `EndingSoon` into `OfferRail` (`id, title, lead, href, link, deals, tinted`),
same markup. `tinted` is the current `border-y border-line bg-paper-2`; Ending soon must render exactly as now.

**`apps/web/src/app/(site)/page.tsx`**: order is Hero, Explorer, Sales, Compare, Ending soon, **Biggest discounts**, **New today**,
How it works. Nothing existing moves.

| Rail              | Query                                                                          | Link                                | Tinted |
| ----------------- | ------------------------------------------------------------------------------ | ----------------------------------- | ------ |
| Ending soon       | unchanged                                                                      | unchanged                           | yes    |
| Biggest discounts | reuse `top`, `page_size` 6 to 8; pass `top.items.slice(0, 6)` to `pickCompare` | `/deals`                            | no     |
| New today         | `new_today: true, sort: "newest", page_size: 8`                                | `/deals?new_today=true&sort=newest` | yes    |

**`apps/web/src/components/layout/site-header.tsx`**: after Sales, map `getCategories()` (the footer already uses it) to `<li>` items with the
existing `link` classes. Phones already show this list as a sideways-scrolling second row, so the links join it. Between `sm` and `xl` they are hidden
(`sm:max-xl:hidden`) because the bar would wrap. Update the outdated comment. The fit at 1280px is my estimate from the
class sizes, so it must be checked; if it wraps, raise the breakpoint rather than shrinking anything.

**`docs/architecture.md`**: list the new params and home rails.

### 4.3 The hardcoded `CATEGORIES` map

Keep it as existing debt. `parseCategory` uses it to guard `?category=` against the API's four-value enum, and the explorer needs its
blurbs, which the API does not have. New code takes names and lists only from the API. It still calls `parseCategory`.

### 4.4 Next.js 16 notes (checked in `node_modules/next/dist/docs`, at the repo root)

- `searchParams` is a promise and `useSearchParams` needs a Suspense boundary. Both are already handled in `/deals`; keep new code inside `Deals`.
- `"use cache"` keys include the arguments, so each brand category caches separately.
- Custom errors lose their class and `status` when they leave a cached function. The new getters must not rely on `instanceof ApiError` outside it.
- With `partialPrefetching`, links to the same route share one prefetch, so the extra header links add no per-category prefetch.

## 5. States

| Piece           | Loading                    | Empty                                        | Error                                                 |
| --------------- | -------------------------- | -------------------------------------------- | ----------------------------------------------------- |
| Header links    | existing header fallback   | no links                                     | as today for the header                               |
| Chip row        | existing `/deals` skeleton | row not rendered                             | existing "We couldn't load the offers" with Try again |
| Brand, Location | same                       | select not rendered                          | same                                                  |
| Results         | same                       | existing "No offers match these filters" box | same                                                  |
| Home rails      | existing home skeleton     | rail not rendered                            | same                                                  |

Phone: chips scroll sideways like the category pills; rails scroll and snap like Ending soon; selects are full width.

Permissions: all reads are public. No auth change.

## 6. Tasks

Run `lint:web` and `typecheck:web` for each; run the full `lint`, `typecheck`, `test`, then `test:e2e` (not alongside pytest) at the end.

| Task   | Covers      | Files                                               | Verify                                                                                                         |
| ------ | ----------- | --------------------------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| TASK-0 | all         | none                                                | Take "before" screenshots of `/`, `/deals`, `/compare`, `/saved` at 375, 768, 1280, 1440                       |
| TASK-1 | REQ-2, 3, 5 | `lib/deals.ts`, `deals/page.tsx`                    | With `MIN_SUBCATEGORY_OFFERS=1` locally, chips filter and reload keeps them; default shows only the large ones |
| TASK-2 | REQ-3       | `deal-filters.tsx`, `deals/page.tsx`                | Selects appear with e2e data and are absent with dev data                                                      |
| TASK-3 | REQ-4       | `sections.tsx`, `(site)/page.tsx`                   | Ending soon matches its screenshot; new rails link correctly                                                   |
| TASK-4 | REQ-1       | `site-header.tsx`                                   | One row at 1280 and 1440; 768 unchanged; phone row scrolls. Needs answer 1                                     |
| TASK-5 | REQ-6       | `deal-filters.tsx`                                  | At 375px results come soon after the heading; desktop unchanged. Needs answer 2                                |
| TASK-6 | all         | `e2e_seed.py`, `test_e2e_seed.py`, `browse.spec.ts` | Section 7 passes                                                                                               |
| TASK-7 | all         | `docs/architecture.md`                              | "After" screenshots differ from "before" only where this plan says so                                          |

## 7. E2E

**Seed (`apps/api/src/sahi_deal/db/e2e_seed.py`, test data only):** give the 30 snack packs `subcategory_id` = `bakery` (a child of food; 30 passes
the threshold, so no env override), `brand` = "E2E Foods", `ends_at` = now + 5 days, and refresh all of these plus `first_seen_at` = now in the upsert, so
reruns on an old database still count as new today. The demo store already has area "Kathmandu". Offer totals do not change; add one
assertion to `test_e2e_seed.py` that `/categories/tree` returns bakery.

**Add to `browse.spec.ts`:**

1. Header: Main nav, Clothing, gives `/deals?category=clothing` and the heading "Clothing."
2. Chips: Food pill, then Bakery in "Types of Food", gives `/deals?category=food&subcategory=bakery`; only snack packs. Then Electronics
   gives `/deals?category=electronics`.
3. Brand and Location: picking each updates the URL and adds a chip; reload keeps them; Clear all removes them.
4. Home: Ending soon, Biggest discounts and New today are visible; the New today link gives a filtered page with a removable chip.
5. `/deals?sale=no-longer-running` shows the empty box and a removable "Ended sale" chip.
6. At 375px wide: filters start hidden, open with the button, and the page does not scroll sideways (only if question 2 is yes).

**Existing specs:** expected to pass unedited. If one fails, treat it as a regression first. `browse.spec.ts:116` ("a search with no match explains why") is
reported as already flaky. Its cause is not known; rerun it alone, compare with `main`, and do not loosen it here.

## 8. Risks

| Risk                                                    | Mitigation                                                                                           |
| ------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| The look drifts, as in the first attempt                | TASK-0 screenshots, copied class strings, no `globals.css` edits, branch from freshly fetched `main` |
| The header wraps at 1280px, or when a category is added | Check with a sale running (widest case); raise the breakpoint                                        |
| Brand, Location and the campaign band look "missing"    | Tell the user up front (section 2)                                                                   |
| Biggest discounts repeats the receipt's offers          | Question 3                                                                                           |
| Home gets longer and loads up to 16 more cards          | Capped at 8 per rail; images lazy-load by default in `next/image`                                    |

**Existing debt, left alone:** the `CATEGORIES` map; shop counts in the sidebar ignore the picked category; when nobody has searched, the hero
pills search for a category's name (`?q=Food`) instead of opening the category; the category pill row has no "Other".

## 9. Open questions

1. **Add the category links to the header?** Default: **yes**. You asked for them and your design boards show them, but the current header left them
   out on purpose.
2. **On phones and tablets, fold the filters behind a "Show filters" button?** Default: **yes**. It is the one change to how an existing part looks, and only
   below 1024px. Without it, people scroll past every filter to reach the offers.
3. **Add a "Biggest discounts" rail as well as the receipt?** Default: **yes**, since you asked for the section. It repeats the receipt's five offers.
4. **Is "Sales running now" your campaign banner?** Default: **yes, no new banner**. It matches your design and already sits above Ending soon.
5. **Ship Brand and Location now, hidden until there is data?** Default: **yes**. They appear by themselves once brands and shop areas are filled in,
   which is separate work.
