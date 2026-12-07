# Current app before the redesign (2026-12-07)

Hand inventory in place of the REA pass (REA unavailable). The redesign boards are in this folder.

## API (FastAPI)

| Route                  | operation_id      | Redesign                                                                                 |
| ---------------------- | ----------------- | ---------------------------------------------------------------------------------------- |
| `GET /health`          | `get_health`      | keep                                                                                     |
| `GET /deals`           | `list_deals`      | extend: multiple stores, `ending_within_days`, `sort=ending_soon`, `ends_at`, `is_saved` |
| `GET /deals/{deal_id}` | `get_deal`        | extend: `description`, `details`, `ends_at`                                              |
| `GET /categories`      | `list_categories` | keep, add `GET /categories/stats`                                                        |
| `GET /stores`          | `list_stores`     | extend with deal counts                                                                  |
| `POST /auth/signup`    | `signup`          | remove (Google only)                                                                     |
| `POST /auth/login`     | `login`           | remove (Google only)                                                                     |
| `POST /auth/logout`    | `logout`          | keep                                                                                     |
| `GET /auth/me`         | `get_me`          | keep, return name and avatar                                                             |

New: compare and history, similar, sale events, saved offers, newsletter, price alerts, reports,
popular searches, Google OAuth.

## Tables

`users` (email, password_hash, display_name), `categories`, `stores`, `products`, `reviews`,
`scrape_runs`. `reviews` has no screen in the redesign: the table stays, and no review UI is built.

## Web (Next.js 16)

- Routes: `/`, `/deals`, `/deals/[id]`, `/login`, `/signup`, plus `error.tsx` and `not-found.tsx`.
- Components to be replaced: `components/{auth,home,layout,deals}` and the restyled `components/ui`.
- Kept as they are: `lib/api/*` (typed client), `lib/deals.ts` (fetch helpers, URL param parsing),
  `lib/forms.ts`.
- Public assets: `public/auth/*` and `public/home/*`, to be replaced by the redesign's WebP assets.
