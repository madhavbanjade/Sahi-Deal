import type { Metadata } from "next";
import Form from "next/form";
import Link from "next/link";
import { Suspense } from "react";

import { DealCard } from "@/components/deals/deal-card";
import { DealFilters, SortSelect } from "@/components/deals/deal-filters";
import { ProductShot } from "@/components/deals/product-shot";
import {
  DISCOUNTS,
  getBrands,
  getCategoryStats,
  getCategoryTree,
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

/** A free-text filter value cut to the API's limit, or nothing. */
function parseText(value: string | undefined): string | undefined {
  // Control characters (a NUL makes Postgres reject the query) are dropped.
  return (
    value
      ?.replace(/[\x00-\x1f\x7f]/g, "")
      .trim()
      .slice(0, 80) || undefined
  );
}

const pill =
  "pill2 inline-flex min-h-11 items-center gap-1.5 rounded-full px-4 text-[15px] font-medium no-underline";

function Pill({
  href,
  on,
  name,
  count,
}: {
  href: string;
  on: boolean;
  name: string;
  count: number;
}) {
  return (
    <Link
      href={href}
      aria-current={on ? "page" : undefined}
      className={`${pill} flex-none border ${on ? "border-mustard bg-mustard text-mustard-ink" : "border-forest-line text-on-forest hover:border-on-forest-soft"}`}
    >
      {name}{" "}
      <span className="text-sm opacity-75 tabular-nums">
        {formatCount(count)}
      </span>
    </Link>
  );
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
  const rawSub = first(raw.subcategory);
  const subcategory =
    rawSub && /^[a-z0-9-]{1,40}$/.test(rawSub) ? rawSub : undefined;
  const brand = parseText(first(raw.brand));
  const area = parseText(first(raw.area));
  const newToday = first(raw.new_today) === "true";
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
    subcategory,
    brand,
    area,
    new_today: newToday || undefined,
    sort,
    page_size: PAGE_SIZE,
  };
  const [results, allStores, stats, sales, feed, everything, tree, brands] =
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
      getCategoryTree(),
      getBrands(subcategory ?? category),
    ]);
  // A shop with no live offers (sale over, or not checked lately) is not worth a filter row.
  const stores = allStores.filter((s) => s.deal_count > 0);
  const deals = results.flatMap((r) => r.items);
  const total = results[0]?.total ?? 0;
  const event = sale ? sales.find((s) => s.slug === sale) : undefined;
  const root = tree.find((c) => c.slug === category);
  const children = root?.children ?? [];
  const subName =
    subcategory &&
    (tree.flatMap((c) => c.children).find((c) => c.slug === subcategory)
      ?.name ??
      subcategory);
  const base = {
    q,
    category,
    store,
    min_price: minPrice,
    max_price: maxPrice,
    min_discount: minDiscount,
    ending_within_days: ending ? "3" : undefined,
    sale,
    subcategory,
    brand,
    area,
    new_today: newToday ? "true" : undefined,
    sort: sort === "discount_desc" ? undefined : sort,
  };

  const active = [
    ...(sale
      ? [
          {
            label: event?.name ?? "Ended sale",
            href: dealsHref({ ...base, sale: undefined }),
          },
        ]
      : []),
    ...(subName
      ? [
          {
            label: subName,
            href: dealsHref({
              ...base,
              subcategory: undefined,
              brand: undefined,
            }),
          },
        ]
      : []),
    ...(brand
      ? [{ label: brand, href: dealsHref({ ...base, brand: undefined }) }]
      : []),
    ...(area
      ? [{ label: area, href: dealsHref({ ...base, area: undefined }) }]
      : []),
    ...(newToday
      ? [
          {
            label: "New today",
            href: dealsHref({ ...base, new_today: undefined }),
          },
        ]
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
  const title = event
    ? event.name
    : q
      ? `Results for “${q}”`
      : (subName ?? root?.name ?? "All deals");

  return (
    <>
      <section className="overflow-clip bg-forest text-on-forest">
        <div className="mx-auto max-w-content px-4 pt-10 sm:px-8 lg:px-16 lg:pt-14">
          <nav
            aria-label="Breadcrumb"
            className="m-0 text-sm text-on-forest-label"
          >
            <Link href="/" className="ulink no-underline">
              Home
            </Link>{" "}
            <span aria-hidden="true">/</span> {title}
          </nav>
          <div className="mt-4 grid items-end gap-x-16 gap-y-8 lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]">
            <h1 className="rise m-0 font-display text-[clamp(3.25rem,1rem+7vw,8rem)]/[0.92] font-medium tracking-[-0.045em]">
              {title}
              <span className="text-mustard">.</span>
            </h1>
            <div className="min-w-0 pb-2">
              <p className="m-0 max-w-[46ch] text-lg/[1.55] text-on-forest-soft">
                <b className="font-semibold text-on-forest">
                  {formatCount(everything.total)} offers
                </b>{" "}
                from {stores.length} {stores.length === 1 ? "shop" : "shops"}{" "}
                across Nepal. Every price comes from the shop&apos;s own
                website, and expired offers are already gone.
              </p>
              <Form
                action="/deals"
                role="search"
                className="mt-5 flex flex-wrap gap-2 rounded-2xl bg-surface p-1.5 focus-within:outline-3 focus-within:outline-offset-2 focus-within:outline-mustard"
              >
                <label htmlFor="dq" className="sr-only">
                  Search deals
                </label>
                {category ? (
                  <input type="hidden" name="category" value={category} />
                ) : null}
                {subcategory ? (
                  <input type="hidden" name="subcategory" value={subcategory} />
                ) : null}
                <span className="flex min-w-0 flex-[1_1_200px] items-center gap-2.5 pl-2.5 text-muted">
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
                  className="btn gobtn min-h-12 flex-[1_1_auto] rounded-xl border-0 bg-green px-6 font-display text-base font-semibold text-surface sm:flex-none"
                >
                  Search
                </button>
              </Form>
            </div>
          </div>
        </div>

        {feed.items.length > 0 ? (
          <div className="mx-auto mt-12 max-w-content">
            <h2 className="m-0 px-4 font-display text-xl font-medium text-mustard sm:px-8 lg:px-16">
              Just added
            </h2>
            {/* The washing line: new offers hang from it on pegs, freshly put up. */}
            <div className="relative mt-2 overflow-x-auto pb-12">
              <svg
                aria-hidden="true"
                className="pointer-events-none absolute top-5 left-0 h-12 w-full min-w-[1100px]"
                viewBox="0 0 1000 48"
                preserveAspectRatio="none"
              >
                <path
                  d="M0 4 Q500 44 1000 4"
                  fill="none"
                  className="stroke-on-forest-label"
                  strokeWidth={1.5}
                  vectorEffect="non-scaling-stroke"
                />
              </svg>
              <ul className="relative m-0 flex min-w-[1100px] list-none justify-between gap-4 px-4 pt-5 sm:px-8 lg:px-16">
                {feed.items.slice(0, 6).map((f, i, all) => {
                  // Sag of the line at this card's centre, so each peg sits on it.
                  const x = (i + 0.5) / all.length;
                  const sag = Math.round(40 * x * (1 - x) * 4 * 0.5);
                  return (
                    <li
                      key={f.id}
                      className="w-[160px] flex-none"
                      style={{ marginTop: sag }}
                    >
                      <Link
                        href={`/deals/${f.id}`}
                        className="hang group relative block text-ink no-underline"
                        style={
                          {
                            "--i": i,
                            "--r": `${i % 2 ? 3 : -3}deg`,
                          } as React.CSSProperties
                        }
                      >
                        <span
                          aria-hidden="true"
                          className="absolute -top-3 left-1/2 z-10 h-7 w-3 -translate-x-1/2 rounded-[3px] bg-mustard shadow-soft"
                        />
                        <span className="block rounded-xl bg-surface p-1.5 shadow-raised transition-transform duration-[var(--dur-short)] ease-[var(--ease-out)] group-hover:-translate-y-1">
                          <span className="relative block">
                            <ProductShot
                              src={f.image_url}
                              alt=""
                              index={i}
                              sizes="160px"
                              className="rounded-lg"
                            />
                            <span className="absolute right-1.5 bottom-1.5 rounded-md bg-rust px-1.5 py-0.5 text-sm font-semibold text-surface tabular-nums">
                              -{formatPct(f.discount_pct)}
                            </span>
                          </span>
                          <span className="ulink block truncate px-1 pt-2 text-sm font-medium">
                            {f.name}
                          </span>
                          <span className="block px-1 pb-0.5 font-display text-base font-semibold tabular-nums">
                            {formatNpr(f.discounted_price)}
                          </span>
                        </span>
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </div>
          </div>
        ) : null}
        <div className="border-t border-forest-rule">
          <nav
            aria-label="Category"
            className="mx-auto flex max-w-content gap-2 overflow-x-auto px-4 py-4 sm:px-8 lg:px-16"
          >
            {[
              { slug: undefined, name: "All", deal_count: everything.total },
              ...stats,
            ].map((c) => (
              <Pill
                key={c.name}
                href={dealsHref({
                  ...base,
                  category: c.slug,
                  subcategory: undefined,
                  brand: undefined,
                  page: undefined,
                })}
                on={(c.slug ?? undefined) === category}
                name={c.name}
                count={c.deal_count}
              />
            ))}
          </nav>
          {root && children.length > 0 ? (
            <nav
              aria-label={`Types of ${root.name}`}
              className="mx-auto flex max-w-content gap-2 overflow-x-auto px-4 pb-4 sm:px-8 lg:px-16"
            >
              <Pill
                href={dealsHref({
                  ...base,
                  subcategory: undefined,
                  brand: undefined,
                  page: undefined,
                })}
                on={!subcategory}
                name={`All ${root.name}`}
                count={root.offer_count}
              />
              {children.map((c) => (
                <Pill
                  key={c.slug}
                  href={dealsHref({
                    ...base,
                    subcategory: c.slug,
                    brand: undefined,
                    page: undefined,
                  })}
                  on={c.slug === subcategory}
                  name={c.name}
                  count={c.offer_count}
                />
              ))}
            </nav>
          ) : null}
        </div>
      </section>

      <div className="mx-auto max-w-content px-4 pt-10 pb-24 sm:px-8 lg:px-16">
        <div className="flex flex-wrap items-start gap-x-12 gap-y-8">
          <DealFilters stores={stores} brands={brands} />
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
                    className="chipx inline-flex min-h-9 items-center gap-1.5 rounded-full border border-chip-line bg-chip-bg px-3 text-sm font-medium text-ink no-underline"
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
              <ul className="m-0 grid list-none grid-cols-[repeat(auto-fill,minmax(min(100%,230px),1fr))] gap-5 p-0">
                {deals.map((d, i) => (
                  <DealCard key={d.id} deal={d} index={i} />
                ))}
              </ul>
            ) : q && active.length === 0 ? (
              <div className="rounded-2xl border-[1.5px] border-dashed border-empty-line px-6 py-12 text-center">
                <p className="m-0 font-display text-[22px] font-medium text-ink">
                  No offers for this yet.
                </p>
                <p className="mt-2 mb-0 text-muted">
                  No shop we track is selling it on sale right now. Check the
                  spelling, or try something broader.
                </p>
              </div>
            ) : (
              <p className="mt-6 mb-0 rounded-2xl border-[1.5px] border-dashed border-empty-line px-6 py-12 text-center text-muted">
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
