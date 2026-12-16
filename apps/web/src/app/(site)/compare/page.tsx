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
    <>
      <p className="m-0 text-sm text-muted">
        <Link href="/">Home</Link> <span aria-hidden="true">/</span> Compare
      </p>
      <div className="mt-[18px] flex flex-wrap items-end justify-between gap-6">
        <div className="max-w-[560px]">
          <h1 className="m-0 font-display text-[clamp(36px,4vw,52px)]/[1.05] font-medium tracking-[-0.01em]">
            Compare prices
          </h1>
          <p className="mt-2.5 mb-0 text-[17px]/[1.55] text-muted">
            Pick any product. We show what every shop charges for it today,
            cheapest first.
          </p>
        </div>
        <Form
          action="/compare"
          role="search"
          className="max-w-[520px] flex-[1_1_420px]"
        >
          <label htmlFor="cq" className="mb-1.5 block text-sm font-semibold">
            Product to compare
          </label>
          <div className="flex gap-2 rounded-[14px] border-[1.5px] border-ink bg-white p-1.5">
            <input
              id="cq"
              name="q"
              type="search"
              maxLength={100}
              defaultValue={q ?? compare?.name}
              className="h-[46px] min-w-0 flex-1 border-0 bg-transparent px-2.5 text-[17px] text-ink outline-none"
            />
            <button
              type="submit"
              className="btn gobtn min-h-[46px] rounded-[10px] border-0 bg-green px-[22px] font-display text-base font-semibold text-white"
            >
              Compare
            </button>
          </div>
          {tryLinks}
        </Form>
      </div>
    </>
  );

  if (!compare || compare.offers.length === 0) {
    return (
      <div className="mx-auto max-w-content px-4 pt-7 pb-24 sm:px-8">
        {header}
        <div className="mt-9 max-w-[560px] rounded-[18px] border border-line bg-white p-6">
          {q ? (
            <p className="m-0 text-sm text-muted">
              Results for &quot;{q}&quot;
            </p>
          ) : null}
          <h2 className="mt-2 mb-0 font-display text-[22px] font-medium">
            No offers for this yet.
          </h2>
          <p className="mt-2 mb-0 leading-[1.55] text-muted">
            No shop we track is selling it on sale right now. Check the
            spelling, or try something broader.
          </p>
        </div>
      </div>
    );
  }

  const offers = [...compare.offers].sort(SORTS[sort][1]);
  const byPrice = [...compare.offers].sort(SORTS.price[1]);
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
    <div className="mx-auto max-w-content px-4 pt-7 pb-24 sm:px-8">
      {header}

      <section
        aria-label="Product summary"
        className="mt-9 flex flex-wrap gap-7 rounded-[18px] border border-line bg-white p-6"
      >
        <ProductShot
          src={low.image_url}
          alt=""
          index={1}
          sizes="180px"
          priority
          className="flex-[0_0_180px] rounded-xl"
        />
        <div className="flex min-w-0 flex-[1_1_260px] flex-col justify-center">
          <span className="text-sm text-muted">{compare.category.name}</span>
          <h2 className="mt-1 mb-0 font-display text-[30px]/[1.15] font-medium">
            {compare.name}
          </h2>
          <span className="mt-2 text-[15px] text-muted">
            {shops === 1
              ? `Only found at ${low.store.name} so far: we look for it in other shops every day.`
              : `Found in ${shops} shops.`}{" "}
            Prices checked <TimeAgo iso={checked} />.
          </span>
        </div>
        <dl className="m-0 grid flex-[1_1_420px] grid-cols-[repeat(auto-fit,minmax(140px,1fr))] self-center border-l border-line">
          {stats.map(([label, value, note, ink]) => (
            <div key={label} className="px-5 py-1.5">
              <dt className="text-[13px] text-muted">{label}</dt>
              <dd
                className={`mt-1 mb-0 font-display text-2xl font-semibold whitespace-nowrap tabular-nums ${ink}`}
              >
                {value}
              </dd>
              <dd className="mt-0.5 mb-0 text-[13px] text-muted">{note}</dd>
            </div>
          ))}
        </dl>
      </section>

      <div className="mt-7 flex flex-wrap items-start gap-7">
        <section
          aria-labelledby="shops-title"
          className="min-w-0 flex-[999_1_600px]"
        >
          <div className="flex flex-wrap items-end justify-between gap-3 border-b border-line">
            <h2
              id="shops-title"
              className="mt-0 mb-3 font-display text-2xl font-medium"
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
                <tr className="text-left text-[13px] text-muted">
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
                          <s className="text-[13px] text-muted">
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
                              ? "border-green bg-green text-white"
                              : "border-ink bg-white text-ink"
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
          <p className="mt-3.5 mb-0 text-[13px] text-muted">
            Prices change on each shop&apos;s website. Check the price there
            before you pay.
          </p>
        </section>

        <aside className="flex min-w-0 flex-[1_1_340px] flex-col gap-5">
          <section
            aria-labelledby="hist-title"
            className="rounded-[18px] border border-line bg-white p-5"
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
        <section aria-labelledby="sim-title" className="mt-16">
          <div className="flex flex-wrap items-end justify-between gap-3 border-b-[1.5px] border-ink pb-3">
            <h2
              id="sim-title"
              className="m-0 font-display text-[28px] font-medium"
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
                    <span className="block text-[13px] text-muted">Now</span>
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
