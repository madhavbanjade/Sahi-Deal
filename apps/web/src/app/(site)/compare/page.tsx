import type { Metadata } from "next";
import Form from "next/form";
import Link from "next/link";
import { Suspense } from "react";

import { PriceAlert } from "@/components/compare/price-alert";
import { PriceChart } from "@/components/compare/price-chart";
import { EndsChip } from "@/components/deals/ends-chip";
import { ProductShot } from "@/components/deals/product-shot";
import { TimeAgo } from "@/components/deals/time-ago";
import type { Schemas } from "@/lib/api";
import {
  getCompare,
  getDeals,
  getPopularSearches,
  getPriceHistory,
  getSimilar,
  pickCompare,
} from "@/lib/deals";
import { formatNpr, formatPct } from "@/lib/format";

import Loading from "./loading";

export const metadata: Metadata = { title: "Compare prices" };

type Deal = Schemas["DealResponse"];

const SORTS = {
  price: [
    "Lowest price",
    (a: Deal, b: Deal) =>
      Number(a.discounted_price) - Number(b.discounted_price),
  ],
  discount: [
    "Biggest discount",
    (a: Deal, b: Deal) => Number(b.discount_pct) - Number(a.discount_pct),
  ],
  ending: [
    "Ending soonest",
    (a: Deal, b: Deal) =>
      (a.ends_at ? Date.parse(a.ends_at) : Infinity) -
      (b.ends_at ? Date.parse(b.ends_at) : Infinity),
  ],
} as const;
type Sort = keyof typeof SORTS;

function first(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

function compareHref(params: { q?: string; id?: number; sort?: Sort }): string {
  const s = new URLSearchParams();
  if (params.q) s.set("q", params.q);
  if (params.id) s.set("id", String(params.id));
  if (params.sort && params.sort !== "price") s.set("sort", params.sort);
  return `/compare${s.size ? `?${s}` : ""}`;
}

export default function ComparePage({ searchParams }: PageProps<"/compare">) {
  return (
    <Suspense fallback={<Loading />}>
      <Compare searchParams={searchParams} />
    </Suspense>
  );
}

async function Compare({
  searchParams,
}: Pick<PageProps<"/compare">, "searchParams">) {
  const raw = await searchParams;
  const q = first(raw.q)?.trim().slice(0, 100) || undefined;
  const idParam = first(raw.id) ?? "";
  const id =
    /^\d{1,15}$/.test(idParam) && Number(idParam) >= 1
      ? Number(idParam)
      : undefined;
  const sortParam = first(raw.sort);
  const sort: Sort =
    sortParam && Object.hasOwn(SORTS, sortParam)
      ? (sortParam as Sort)
      : "price";

  const [compare, popular] = await Promise.all([
    id
      ? getCompare({ product_id: id })
      : q
        ? getCompare({ q })
        : getDeals({ sort: "discount_desc", page_size: 6 }).then((r) =>
            pickCompare(r.items),
          ),
    getPopularSearches(3),
  ]);
  const anchor = id ?? compare?.offers[0]?.id;
  const [history, similar] = anchor
    ? await Promise.all([getPriceHistory(anchor), getSimilar(anchor)])
    : [[], []];

  const tries = popular.filter((p) => p !== q?.toLowerCase());
  const tryLinks =
    tries.length > 0 ? (
      <p className="mt-2.5 mb-0 text-sm text-muted">
        Try:{" "}
        {tries.map((t, i) => (
          <span key={t}>
            {i > 0 ? ", " : null}
            <Link
              href={compareHref({ q: t })}
              className="trylink text-muted decoration-line"
            >
              {t}
            </Link>
          </span>
        ))}
      </p>
    ) : null;

  const header = (
    <div className="min-w-0">
      <nav aria-label="Breadcrumb" className="m-0 text-sm text-muted">
        <Link href="/" className="ulink no-underline">
          Home
        </Link>{" "}
        <span aria-hidden="true">/</span> Compare
      </nav>
      <div className="mt-4 grid items-end gap-x-16 gap-y-8 lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]">
        <h1 className="rise m-0 font-display text-[clamp(3.25rem,1rem+7vw,8rem)]/[0.92] font-medium tracking-[-0.045em]">
          Compare prices
        </h1>
        <div className="min-w-0 pb-2">
          <p className="m-0 max-w-[44ch] text-lg/[1.55] text-muted">
            Pick any product. We show what every shop charges for it today,
            cheapest first.
          </p>
          <Form action="/compare" role="search" className="mt-5">
            <label htmlFor="cq" className="mb-2 block text-sm font-semibold">
              Product to compare
            </label>
            <div className="flex flex-wrap gap-2 rounded-2xl border-[1.5px] border-ink bg-surface p-1.5 focus-within:outline-3 focus-within:outline-offset-2 focus-within:outline-mustard">
              <input
                id="cq"
                name="q"
                type="search"
                maxLength={100}
                defaultValue={q ?? compare?.name}
                className="h-12 min-w-0 flex-[1_1_220px] border-0 bg-transparent px-3 text-[17px] text-ink outline-none"
              />
              <button
                type="submit"
                className="btn gobtn min-h-12 flex-[1_1_auto] rounded-xl border-0 bg-green px-6 font-display text-base font-semibold text-surface sm:flex-none"
              >
                Compare
              </button>
            </div>
            {tryLinks}
          </Form>
        </div>
      </div>
    </div>
  );
  const hero = (side: React.ReactNode) => (
    <section className="border-b border-line">
      <div className="mx-auto flex max-w-content flex-col gap-12 px-4 pt-10 pb-16 sm:px-8 lg:px-16 lg:pt-14">
        {header}
        {side}
      </div>
    </section>
  );

  if (!compare || compare.offers.length === 0) {
    return hero(
      <div className="min-w-0 rounded-3xl border-[1.5px] border-dashed border-empty-line p-8 sm:p-10">
        {q ? (
          <p className="m-0 text-sm text-muted">Results for &quot;{q}&quot;</p>
        ) : null}
        <h2 className="mt-2 mb-0 font-display text-title font-medium">
          No offers for this yet.
        </h2>
        <p className="mt-3 mb-0 max-w-[44ch] leading-[1.55] text-muted">
          No shop we track is selling it on sale right now. Check the spelling,
          or try something broader.
        </p>
      </div>,
    );
  }

  const offers = [...compare.offers].sort(SORTS[sort][1]);
  const byPrice = [...compare.offers].sort(SORTS.price[1]);
  // Price-line positions (6%..94%): proportional to price, but pushed apart so close prices
  // never stack their tags.
  const pins = byPrice.slice(0, 5).reduce<number[]>((acc, o, i, list) => {
    if (list.length === 1) return [50];
    const lo = Number(list[0]!.discounted_price);
    const hi = Number(list.at(-1)!.discounted_price);
    const at = 6 + ((Number(o.discounted_price) - lo) / (hi - lo || 1)) * 88;
    const gap = Math.min(22, 88 / (list.length - 1));
    return [...acc, i === 0 ? 6 : Math.max(at, acc[i - 1]! + gap)];
  }, []);
  const low = byPrice[0]!;
  const high = byPrice.at(-1)!;
  const prices = byPrice.map((o) => Number(o.discounted_price));
  const avg = prices.reduce((a, b) => a + b, 0) / prices.length;
  const shops = new Set(compare.offers.map((o) => o.store.slug)).size;
  const checked = compare.offers.reduce(
    (a, o) => (o.last_seen_at > a ? o.last_seen_at : a),
    "",
  );
  const all = [
    [
      "Lowest price",
      formatNpr(low.discounted_price),
      `at ${low.store.name}`,
      "text-green-hi",
    ],
    [
      "Highest price",
      formatNpr(high.discounted_price),
      `at ${high.store.name}`,
      "text-ink",
    ],
    [
      "Average",
      formatNpr(Math.round(avg)),
      `across ${shops} ${shops === 1 ? "shop" : "shops"}`,
      "text-ink",
    ],
    [
      "You can save",
      formatNpr(prices.at(-1)! - prices[0]!),
      "by picking the lowest",
      "text-rust",
    ],
  ] as const;
  // With one offer, highest, average and saving would only repeat the lowest.
  const stats =
    compare.offers.length > 1
      ? all
      : [["Price", all[0][1], all[0][2], "text-ink"] as const];
  // A round number a little under today's lowest, as the alert's starting point.
  const suggested = Math.max(1, Math.floor((prices[0]! * 0.93) / 50) * 50);

  return (
    <div className="pb-24">
      {hero(
        <section
          aria-label="Product summary"
          className="min-w-0 rounded-[28px] bg-forest p-6 text-on-forest shadow-raised sm:p-8"
        >
          <span className="text-sm text-on-forest-label">
            {compare.category.name}
          </span>
          <h2 className="mt-1 mb-0 line-clamp-2 font-display text-title font-medium">
            {compare.name}
          </h2>
          <p className="mt-2 mb-0 text-[15px] text-on-forest-soft">
            {shops === 1
              ? `Only found at ${low.store.name} so far: we look for it in other shops every day.`
              : `Found in ${shops} shops.`}{" "}
            Prices checked <TimeAgo iso={checked} />.
          </p>
          {/* The price line: each shop pinned where its price falls, cheapest on the left. */}
          <div className="mt-8 grid items-center gap-x-10 gap-y-8 md:grid-cols-[minmax(0,3fr)_minmax(0,9fr)]">
            <ProductShot
              src={low.image_url}
              alt=""
              index={1}
              sizes="240px"
              priority
              className="mx-auto w-full max-w-[240px] -rotate-2 rounded-3xl"
            />
            <div className="min-w-0">
              <ol className="relative m-0 h-[200px] list-none p-0">
                <li
                  aria-hidden="true"
                  className="absolute inset-x-0 top-1/2 h-1 -translate-y-1/2 rounded-full bg-forest-2"
                />
                {byPrice.slice(0, 5).map((o, i, list) => {
                  const edge =
                    list.length === 1
                      ? "-translate-x-1/2"
                      : i === 0
                        ? "-translate-x-4"
                        : i === list.length - 1
                          ? "-translate-x-[calc(100%-1rem)]"
                          : "-translate-x-1/2";
                  const best = i === 0 && list.length > 1;
                  const at = pins[i]!;
                  const up = i % 2 === 0;
                  return (
                    <li
                      key={o.id}
                      className="pin-in absolute top-1/2 w-0"
                      style={
                        {
                          left: `${at}%`,
                          "--i": i,
                          "--from": "0px",
                        } as React.CSSProperties
                      }
                    >
                      <span
                        aria-hidden="true"
                        className={`absolute left-0 h-4 w-4 -translate-x-1/2 -translate-y-1/2 rounded-full border-[3px] border-forest ${best ? "bg-mustard" : "bg-on-forest-label"}`}
                      />
                      <span
                        aria-hidden="true"
                        className={`absolute left-0 h-8 w-px bg-on-forest-label ${up ? "bottom-2" : "top-2"}`}
                      />
                      <span
                        className={`absolute left-0 ${edge} rounded-xl px-3 py-2 text-center whitespace-nowrap ${up ? "bottom-10" : "top-10"} ${
                          best
                            ? "bg-mustard text-mustard-ink"
                            : "bg-forest-2 text-on-forest"
                        }`}
                      >
                        <span className="block text-sm font-medium">
                          {o.store.name}
                          {best ? ", lowest" : ""}
                        </span>
                        <span
                          className={`block font-display font-semibold tracking-[-0.03em] tabular-nums ${best ? "text-2xl/none" : "text-lg/none"}`}
                        >
                          {formatNpr(o.discounted_price)}
                        </span>
                      </span>
                    </li>
                  );
                })}
              </ol>
              <p className="m-0 flex justify-between text-sm text-on-forest-label">
                <span>Cheaper</span>
                <span>Dearer</span>
              </p>
            </div>
          </div>
          {/* One shop: its tag already says the price. */}
          {compare.offers.length > 1 ? (
            <dl className="mt-6 mb-0 grid grid-cols-2 gap-y-5 border-t border-forest-rule pt-5 sm:grid-cols-4">
              {stats.map(([label, value, note], i) => (
                <div
                  key={label}
                  className={`min-w-0 px-4 first:pl-0 ${i % 2 === 1 ? "border-l border-forest-rule" : ""} sm:border-l sm:border-forest-rule sm:first:border-l-0`}
                >
                  <dt className="text-sm text-on-forest-label">{label}</dt>
                  <dd className="mt-1 mb-0 font-display text-xl font-semibold whitespace-nowrap tabular-nums">
                    {value}
                  </dd>
                  <dd className="mt-0.5 mb-0 text-sm text-on-forest-soft">
                    {note}
                  </dd>
                </div>
              ))}
            </dl>
          ) : null}
        </section>,
      )}

      <div className="mx-auto mt-16 grid max-w-content items-start gap-x-12 gap-y-10 px-4 sm:px-8 lg:grid-cols-[minmax(0,8fr)_minmax(0,4fr)] lg:px-16">
        <section aria-labelledby="shops-title" className="min-w-0">
          <div className="flex flex-wrap items-end justify-between gap-3 border-b border-line">
            <h2
              id="shops-title"
              className="mt-0 mb-4 font-display text-section font-medium"
            >
              Every shop&apos;s price
            </h2>
            <nav aria-label="Sort shops" className="flex gap-[22px]">
              {(Object.keys(SORTS) as Sort[]).map((k) => (
                <Link
                  key={k}
                  href={compareHref({ q, id, sort: k })}
                  scroll={false}
                  replace
                  aria-current={k === sort ? "true" : undefined}
                  className={`sorttab -mb-px inline-flex min-h-11 items-center border-b-2 text-[15px] font-medium no-underline ${
                    k === sort
                      ? "border-ink text-ink"
                      : "border-transparent text-muted"
                  }`}
                >
                  {SORTS[k][0]}
                </Link>
              ))}
            </nav>
          </div>
          <div className="relative overflow-x-auto">
            <table className="w-full min-w-[560px] border-collapse text-[15px]">
              <thead>
                <tr className="text-left text-sm text-muted">
                  <th scope="col" className="pt-3 pr-3 pb-2.5 font-medium">
                    Shop
                  </th>
                  <th
                    scope="col"
                    className="px-3 pt-3 pb-2.5 text-right font-medium"
                  >
                    Price
                  </th>
                  <th
                    scope="col"
                    className="px-3 pt-3 pb-2.5 text-right font-medium"
                  >
                    Discount
                  </th>
                  <th scope="col" className="px-3 pt-3 pb-2.5 font-medium">
                    Offer ends
                  </th>
                  <th scope="col" className="pt-3 pb-2.5 pl-3">
                    <span className="sr-only">Link</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {offers.map((o) => {
                  // "Lowest" means nothing with a single shop.
                  const best = o.id === low.id && offers.length > 1;
                  const discounted = Number(o.discount_pct) > 0;
                  return (
                    <tr
                      key={o.id}
                      className={`crow border-t border-line ${best ? "bg-mustard-soft" : ""}`}
                    >
                      <th
                        scope="row"
                        className="py-4 pr-3 text-left font-semibold"
                      >
                        {o.store.name}
                        {best ? (
                          <span className="ml-2 rounded-full bg-mustard px-2 py-0.5 text-xs font-semibold text-mustard-ink">
                            Lowest
                          </span>
                        ) : null}
                      </th>
                      <td className="px-3 py-4 text-right whitespace-nowrap">
                        <span className="font-display text-lg font-semibold tabular-nums">
                          {formatNpr(o.discounted_price)}
                        </span>
                        <br />
                        {discounted ? (
                          <s className="text-sm text-muted">
                            {formatNpr(o.original_price)}
                          </s>
                        ) : null}
                      </td>
                      <td className="px-3 py-4 text-right font-semibold text-rust tabular-nums">
                        {discounted ? (
                          formatPct(o.discount_pct)
                        ) : (
                          <span className="font-normal text-muted">
                            Regular price
                          </span>
                        )}
                      </td>
                      <td className="px-3 py-4">
                        {o.ends_at ? <EndsChip endsAt={o.ends_at} /> : null}
                      </td>
                      <td className="py-4 pl-3 text-right">
                        <a
                          href={o.product_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className={`btn gobtn inline-flex min-h-10 items-center rounded-[10px] border px-4 font-display text-sm font-semibold whitespace-nowrap no-underline ${
                            best
                              ? "border-green bg-green text-surface"
                              : "border-ink bg-surface text-ink"
                          }`}
                        >
                          Go to store
                          <span className="sr-only">: {o.store.name}</span>
                        </a>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <p className="mt-3.5 mb-0 text-sm text-muted">
            Prices change on each shop&apos;s website. Check the price there
            before you pay.
          </p>
        </section>

        <aside className="flex min-w-0 flex-col gap-5 lg:sticky lg:top-24">
          <section
            aria-labelledby="hist-title"
            className="rounded-3xl bg-paper-2 p-6"
          >
            <h2
              id="hist-title"
              className="m-0 font-display text-xl font-medium"
            >
              Lowest price, last 30 days
            </h2>
            <p className="mt-1 mb-0 text-sm text-muted">
              Cheapest shop each day
            </p>
            {history.length > 1 ? (
              <PriceChart points={history} />
            ) : (
              <p className="mt-3.5 mb-0 text-sm/normal text-muted">
                We started tracking this price recently. The chart fills in day
                by day.
              </p>
            )}
          </section>
          <PriceAlert productId={low.id} suggested={suggested} />
        </aside>
      </div>

      {similar.length > 0 ? (
        <section
          aria-labelledby="sim-title"
          className="mx-auto mt-24 max-w-content px-4 sm:px-8 lg:px-16"
        >
          <div className="flex flex-wrap items-end justify-between gap-3 border-b-[1.5px] border-ink pb-3">
            <h2
              id="sim-title"
              className="m-0 font-display text-section font-medium"
            >
              Compare another product
            </h2>
            <span className="text-sm text-muted">
              More {compare.category.name.toLowerCase()} on sale now
            </span>
          </div>
          <ul className="m-0 list-none p-0">
            {similar.map((m, i) => (
              <li key={m.id}>
                <Link
                  href={compareHref({ id: m.id })}
                  className="simrow crow grid grid-cols-[64px_minmax(0,1fr)_auto_auto] items-center gap-[18px] border-b border-line px-2 py-4 text-ink no-underline max-[560px]:grid-cols-[64px_minmax(0,1fr)_auto]"
                >
                  <ProductShot
                    src={m.image_url}
                    alt=""
                    index={i}
                    sizes="64px"
                    className="h-16 w-16"
                  />
                  <span className="min-w-0">
                    <span className="simname block font-display text-lg font-medium">
                      {m.name}
                    </span>
                    <span className="text-sm text-muted">{m.store.name}</span>
                  </span>
                  <span className="text-right">
                    <span className="block text-sm text-muted">Now</span>
                    <span className="font-display text-lg font-semibold tabular-nums">
                      {formatNpr(m.discounted_price)}
                    </span>
                  </span>
                  <span className="font-semibold text-green max-[560px]:hidden">
                    Compare
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      ) : null}
    </div>
  );
}
