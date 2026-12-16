import type { Metadata } from "next";
import Form from "next/form";
import Link from "next/link";
import { Suspense } from "react";

import { DealCard } from "@/components/deals/deal-card";
import { DealFilters, SortSelect } from "@/components/deals/deal-filters";
import { TimeAgo } from "@/components/deals/time-ago";
import {
  DISCOUNTS,
  getCategoryStats,
  getDeals,
  getSaleEvents,
  getStores,
  parseCategory,
  parseSort,
  type DealQuery,
} from "@/lib/deals";
import { formatCount, formatNpr, formatPct } from "@/lib/format";
import { dealsHref } from "@/lib/utils";

import Loading from "./loading";

export const metadata: Metadata = { title: "All deals" };

const PAGE_SIZE = 24;
// "Load more" shows pages 1..N; capped so one URL can't ask for thousands of cards.
const MAX_PAGES = 10;

function first(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

function all(value: string | string[] | undefined): string[] {
  return (Array.isArray(value) ? value : value ? [value] : []).slice(0, 20);
}

/** Whole rupees the API accepts, or nothing. */
function parsePrice(value: string | undefined): string | undefined {
  return value && /^\d{1,9}$/.test(value.trim()) ? value.trim() : undefined;
}

// Its own boundary, not only loading.tsx: moving from /deals/[id] back here stays in this segment.
export default function DealsPage({ searchParams }: PageProps<"/deals">) {
  return (
    <Suspense fallback={<Loading />}>
      <Deals searchParams={searchParams} />
    </Suspense>
  );
}

async function Deals({
  searchParams,
}: Pick<PageProps<"/deals">, "searchParams">) {
  const raw = await searchParams;
  // Clamped to the API limits so a hand-made URL gets an empty state, not a 422.
  const q = first(raw.q)?.trim().slice(0, 100) || undefined;
  const category = parseCategory(first(raw.category));
  const store = all(raw.store).map((s) => s.slice(0, 80));
  const minPrice = parsePrice(first(raw.min_price));
  const maxPrice = parsePrice(first(raw.max_price));
  const minDiscount = DISCOUNTS.find(
    ([, v]) => v && v === first(raw.min_discount),
  )?.[1];
  const ending = first(raw.ending_within_days) === "3" ? 3 : undefined;
  const sale = first(raw.sale)?.slice(0, 80) || undefined;
  const sort = parseSort(first(raw.sort)) ?? "discount_desc";
  const pages = Math.min(
    Math.max(Number.parseInt(first(raw.page) ?? "1", 10) || 1, 1),
    MAX_PAGES,
  );

  const query: DealQuery = {
    q,
    category,
    store: store.length ? store : undefined,
    min_price: minPrice,
    max_price: maxPrice,
    min_discount: minDiscount,
    ending_within_days: ending,
    sale,
    sort,
    page_size: PAGE_SIZE,
  };
  const [results, allStores, stats, sales, feed, everything] =
    await Promise.all([
      Promise.all(
        Array.from({ length: pages }, (_, i) =>
          getDeals({ ...query, page: i + 1 }),
        ),
      ),
      getStores(),
      getCategoryStats(),
      getSaleEvents(),
      getDeals({ sort: "newest", page_size: 8 }),
      getDeals({ page_size: 1 }),
    ]);
  // A shop with no live offers (sale over, or not checked lately) is not worth a filter row.
  const stores = allStores.filter((s) => s.deal_count > 0);
  const deals = results.flatMap((r) => r.items);
  const total = results[0]?.total ?? 0;
  const event = sale ? sales.find((s) => s.slug === sale) : undefined;
  const base = {
    q,
    category,
    store,
    min_price: minPrice,
    max_price: maxPrice,
    min_discount: minDiscount,
    ending_within_days: ending ? "3" : undefined,
    sale,
    sort: sort === "discount_desc" ? undefined : sort,
  };

  const active = [
    ...(event
      ? [{ label: event.name, href: dealsHref({ ...base, sale: undefined }) }]
      : []),
    ...store.map((s) => ({
      label: stores.find((x) => x.slug === s)?.name ?? s,
      href: dealsHref({ ...base, store: store.filter((x) => x !== s) }),
    })),
    ...(minPrice || maxPrice
      ? [
          {
            label: `${minPrice ? formatNpr(minPrice) : "Rs 0"} to ${maxPrice ? formatNpr(maxPrice) : "any"}`,
            href: dealsHref({
              ...base,
              min_price: undefined,
              max_price: undefined,
            }),
          },
        ]
      : []),
    ...(minDiscount
      ? [
          {
            label: `${minDiscount}% or more off`,
            href: dealsHref({ ...base, min_discount: undefined }),
          },
        ]
      : []),
    ...(ending
      ? [
          {
            label: "Ends in 3 days or less",
            href: dealsHref({ ...base, ending_within_days: undefined }),
          },
        ]
      : []),
  ];
  const title = event ? event.name : q ? `Results for “${q}”` : "All deals";
  const pillBase =
    "pill2 inline-flex min-h-10 items-center gap-1.5 rounded-full px-4 text-[15px] font-medium no-underline";

  return (
    <>
      <section className="relative overflow-hidden border-b border-sand bg-cream-2">
        <div className="mx-auto flex max-w-content flex-wrap items-center gap-x-14 gap-y-8 px-4 pt-9 pb-10 sm:px-8">
          <div className="min-w-0 flex-[999_1_520px]">
            <p className="rise m-0 text-sm text-muted">
              <Link href="/">Home</Link> <span aria-hidden="true">/</span>{" "}
              {title}
            </p>
            <h1 className="rise d1 mt-3.5 mb-0 font-display text-[clamp(44px,5.4vw,72px)]/none font-medium tracking-[-0.02em]">
              {title}
              <span className="text-orange">.</span>
            </h1>
            <p className="rise d2 mt-3.5 mb-0 max-w-[46ch] text-lg/[1.55] text-muted">
              <b className="font-semibold text-ink">
                {formatCount(everything.total)} offers
              </b>{" "}
              from {stores.length} {stores.length === 1 ? "shop" : "shops"}{" "}
              across Nepal. Every price comes from the shop&apos;s own website,
              and expired offers are already gone.
            </p>
            <Form
              action="/deals"
              role="search"
              className="rise d3 mt-6 flex max-w-[600px] gap-2 rounded-[14px] border-[1.5px] border-ink bg-white p-1.5 shadow-[5px_5px_0_var(--ink)]"
            >
              <label htmlFor="dq" className="sr-only">
                Search deals
              </label>
              {category ? (
                <input type="hidden" name="category" value={category} />
              ) : null}
              <span className="flex flex-1 items-center gap-2.5 pl-2.5 text-muted">
                <svg
                  width="20"
                  height="20"
                  viewBox="0 0 24 24"
                  aria-hidden="true"
                >
                  <circle
                    cx="11"
                    cy="11"
                    r="7"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth={2}
                  />
                  <path
                    d="M16.5 16.5L21 21"
                    stroke="currentColor"
                    strokeWidth={2}
                    strokeLinecap="round"
                  />
                </svg>
                <input
                  id="dq"
                  name="q"
                  type="search"
                  maxLength={100}
                  defaultValue={q}
                  placeholder="Search a product, shop or brand"
                  className="h-12 min-w-0 flex-1 border-0 bg-transparent text-[17px] text-ink outline-none"
                />
              </span>
              <button
                type="submit"
                className="btn gobtn min-h-12 rounded-[10px] border-0 bg-green px-[22px] font-display text-base font-semibold text-white"
              >
                Search
              </button>
            </Form>
          </div>
          {feed.items.length > 0 ? (
            <div className="rise d2 relative min-w-0 flex-[1_1_340px]">
              <div className="overflow-hidden rounded-[18px] border border-sand bg-white shadow-[0_18px_40px_rgba(120,72,10,0.12)]">
                <div className="flex items-center gap-2 border-b border-line px-[18px] py-3.5 text-sm font-semibold">
                  <span className="pulse h-2 w-2 rounded-full bg-green" />
                  Just added
                </div>
                <div aria-hidden="true" className="h-[228px] overflow-hidden">
                  <ul className="feed m-0 list-none p-0">
                    {[...feed.items, ...feed.items].map((f, i) => (
                      <li
                        key={i}
                        className="grid grid-cols-[minmax(0,1fr)_auto] gap-x-3 gap-y-0.5 border-b border-line px-[18px] py-[11px]"
                      >
                        <span className="truncate text-[15px] font-semibold">
                          {f.name}
                        </span>
                        <span className="font-display text-[15px] font-semibold tabular-nums">
                          {formatNpr(f.discounted_price)}
                        </span>
                        <span className="text-[13px] text-muted">
                          {f.store.name}, <TimeAgo iso={f.first_seen_at} />
                        </span>
                        <span className="text-right text-[13px] font-semibold text-rust">
                          {formatPct(f.discount_pct)} off
                        </span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          ) : null}
        </div>
        <div className="mx-auto max-w-content px-4 pb-7 sm:px-8">
          <nav aria-label="Category" className="flex flex-wrap gap-2">
            {[
              { slug: undefined, name: "All", deal_count: everything.total },
              ...stats,
            ].map((c) => {
              const on = (c.slug ?? undefined) === category;
              return (
                <Link
                  key={c.name}
                  href={dealsHref({
                    ...base,
                    category: c.slug,
                    page: undefined,
                  })}
                  aria-current={on ? "page" : undefined}
                  className={`${pillBase} ${on ? "border border-ink bg-ink text-white" : "border border-pill-line bg-white text-ink"}`}
                >
                  {c.name}{" "}
                  <span className="text-[13px] opacity-70 tabular-nums">
                    {formatCount(c.deal_count)}
                  </span>
                </Link>
              );
            })}
          </nav>
        </div>
      </section>

      <div className="mx-auto max-w-content px-4 pt-8 pb-[88px] sm:px-8">
        <div className="flex flex-wrap items-start gap-8">
          <DealFilters stores={stores} />
          <section aria-label="Results" className="min-w-0 flex-[999_1_600px]">
            <div className="mb-[18px] flex flex-wrap items-center justify-between gap-3">
              <p className="m-0 text-[15px] text-muted" aria-live="polite">
                Showing{" "}
                <b className="font-semibold text-ink">
                  {formatCount(deals.length)}
                </b>{" "}
                of {formatCount(total)} offers
              </p>
              <SortSelect value={sort} />
            </div>
            {active.length > 0 ? (
              <div className="-mt-1 mb-[18px] flex flex-wrap gap-2">
                {active.map((a) => (
                  <Link
                    key={a.label}
                    href={a.href}
                    scroll={false}
                    aria-label={`Remove filter ${a.label}`}
                    className="chipx inline-flex min-h-[34px] items-center gap-1.5 rounded-full border border-chip-line bg-chip-bg px-3 text-sm font-medium text-ink no-underline"
                  >
                    {a.label}
                    <svg
                      width="12"
                      height="12"
                      viewBox="0 0 24 24"
                      aria-hidden="true"
                    >
                      <path
                        d="M6 6l12 12M18 6L6 18"
                        stroke="currentColor"
                        strokeWidth={2.4}
                        strokeLinecap="round"
                      />
                    </svg>
                  </Link>
                ))}
              </div>
            ) : null}
            {deals.length > 0 ? (
              <ul className="m-0 grid list-none grid-cols-[repeat(auto-fill,minmax(min(100%,240px),1fr))] gap-5 p-0">
                {deals.map((d, i) => (
                  <DealCard key={d.id} deal={d} index={i} />
                ))}
              </ul>
            ) : q && active.length === 0 ? (
              <div className="rounded-[14px] border border-dashed border-empty-line p-7 text-center">
                <p className="m-0 font-display text-[22px] font-medium text-ink">
                  No offers for this yet.
                </p>
                <p className="mt-2 mb-0 text-muted">
                  No shop we track is selling it on sale right now. Check the
                  spelling, or try something broader.
                </p>
              </div>
            ) : (
              <p className="mt-6 mb-0 rounded-[14px] border border-dashed border-empty-line p-7 text-center text-muted">
                No offers match these filters. Try removing one.
              </p>
            )}
            {deals.length > 0 ? (
              <div className="mt-10 flex flex-col items-center gap-2.5">
                <span className="text-sm text-muted">
                  You&apos;ve seen {formatCount(deals.length)} of{" "}
                  {formatCount(total)}
                </span>
                {deals.length < total && pages < MAX_PAGES ? (
                  <Link
                    href={dealsHref({ ...base, page: String(pages + 1) })}
                    scroll={false}
                    className="btn morebtn inline-flex min-h-12 items-center rounded-full border-[1.5px] border-ink bg-transparent px-7 font-display text-base font-semibold text-ink no-underline"
                  >
                    Load more offers
                  </Link>
                ) : null}
              </div>
            ) : null}
          </section>
        </div>
      </div>
    </>
  );
}
