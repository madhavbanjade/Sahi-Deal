import Form from "next/form";
import Link from "next/link";

import { FallingPrice } from "@/components/deals/price-tag";
import { ProductShot } from "@/components/deals/product-shot";
import type { Schemas } from "@/lib/api";
import { formatNpr, formatPct } from "@/lib/format";

type Deal = Schemas["DealResponse"];
type Store = Schemas["StoreWithCountResponse"];

function SearchIcon() {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true">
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
  );
}

/** The day's biggest cut as a swing tag on a pin: the old price struck, the new one falling. */
function SwingTag({ deal }: { deal: Deal }) {
  return (
    <Link
      href={`/deals/${deal.id}`}
      className="tag-swing group relative block w-[min(72vw,230px)] -rotate-3 text-mustard-ink no-underline"
    >
      <svg
        aria-hidden="true"
        width="2"
        height="56"
        className="mx-auto block"
        viewBox="0 0 2 56"
      >
        <path d="M1 0V56" className="stroke-on-forest-soft" strokeWidth={2} />
      </svg>
      <span className="relative block rounded-[24px] bg-mustard p-3 pt-8 shadow-raised transition-transform duration-[var(--dur-short)] ease-[var(--ease-out)] group-hover:-translate-y-1">
        <span
          aria-hidden="true"
          className="absolute top-3 left-1/2 h-3.5 w-3.5 -translate-x-1/2 rounded-full border-2 border-mustard-ink bg-forest"
        />
        <ProductShot
          src={deal.image_url}
          alt=""
          index={1}
          priority
          sizes="210px"
          className="rounded-2xl"
        />
        <span className="mt-3 block px-1 text-sm font-medium">
          Biggest cut right now, at {deal.store.name}
        </span>
        <span className="mt-0.5 line-clamp-1 px-1 text-[15px] font-semibold">
          {deal.name}
        </span>
        <span className="mt-2 flex items-end justify-between gap-2 px-1">
          <span>
            <span className="block text-sm tabular-nums">
              <span className="strike-draw">
                {formatNpr(deal.original_price)}
              </span>
              <span className="sr-only"> before, now</span>
            </span>
            <span className="block font-display text-[2rem]/none font-semibold tracking-[-0.04em] tabular-nums">
              <FallingPrice
                from={deal.original_price}
                to={deal.discounted_price}
                delay={1500}
              />
            </span>
          </span>
          <span className="mb-0.5 rounded-lg bg-rust px-2 py-1 font-display text-sm font-semibold text-surface tabular-nums">
            {formatPct(deal.discount_pct)} off
          </span>
        </span>
      </span>
    </Link>
  );
}

/** Today's biggest cuts printed as a till receipt, totalled at the foot. */
function Receipt({ deals }: { deals: Deal[] }) {
  const now = deals.reduce((a, d) => a + Number(d.discounted_price), 0);
  const was = deals.reduce((a, d) => a + Number(d.original_price), 0);
  return (
    <div className="relative">
      <div
        aria-hidden="true"
        className="relative z-10 mx-auto h-5 rounded-full border border-forest-line bg-night"
      />
      <div className="-mt-2.5 overflow-clip px-3">
        <div className="print receipt bg-surface px-6 pt-8 pb-10 text-ink">
          <p className="m-0 flex items-baseline justify-between gap-3 border-b border-dashed border-sand-dark pb-3 text-sm text-muted">
            <span className="font-logo text-lg font-bold text-ink">
              Sahi Deal
            </span>
            <span>Today&apos;s biggest cuts</span>
          </p>
          <ol className="m-0 list-none p-0">
            {deals.map((d) => (
              <li key={d.id} className="border-b border-dashed border-line">
                <Link
                  href={`/deals/${d.id}`}
                  className="srow grid grid-cols-[minmax(0,1fr)_auto] gap-x-4 rounded-md px-1 py-2.5 text-ink no-underline"
                >
                  <span className="ulink truncate text-[15px] font-medium">
                    {d.name}
                  </span>
                  <span className="text-right font-semibold tabular-nums">
                    {formatNpr(d.discounted_price)}
                  </span>
                  <span className="truncate text-sm text-muted">
                    {d.store.name}
                  </span>
                  <s className="text-right text-sm text-muted tabular-nums">
                    {formatNpr(d.original_price)}
                  </s>
                </Link>
              </li>
            ))}
          </ol>
          <dl className="m-0 mt-4 grid grid-cols-[1fr_auto] gap-y-1 text-[15px]">
            <dt className="text-muted">All {deals.length}, at these prices</dt>
            <dd className="m-0 text-right font-semibold tabular-nums">
              {formatNpr(Math.round(now))}
            </dd>
            <dt className="self-end font-display text-lg font-semibold">
              You save
            </dt>
            <dd className="m-0 text-right font-display text-[2rem]/none font-semibold tracking-[-0.03em] text-green-hi tabular-nums">
              {formatNpr(Math.round(was - now))}
            </dd>
          </dl>
          <div aria-hidden="true" className="barcode mt-6 h-10 opacity-80" />
        </div>
      </div>
    </div>
  );
}

/**
 * "What's cheap today?" on a forest field: the search on the left; on the right a till
 * receipt prints today's biggest cuts while the biggest of all swings in on a price tag.
 */
export function Hero({
  popular,
  top,
  stores,
}: {
  popular: string[];
  top: Deal[];
  stores: Store[];
}) {
  const lead = top[0];
  const live = stores.filter((s) => s.deal_count > 0);
  return (
    <section className="relative overflow-clip bg-forest text-on-forest">
      {lead ? (
        <span
          aria-hidden="true"
          className="pointer-events-none absolute -right-8 -bottom-16 font-display text-[clamp(12rem,26vw,26rem)]/none font-semibold tracking-[-0.06em] text-forest-2 select-none"
        >
          {formatPct(lead.discount_pct)}
        </span>
      ) : null}
      <div className="relative mx-auto grid max-w-content items-center gap-x-12 gap-y-12 px-4 pt-12 pb-16 sm:px-8 lg:min-h-[calc(100dvh-69px)] lg:grid-cols-[minmax(0,6fr)_minmax(0,6fr)] lg:px-16 lg:py-14">
        <div className="min-w-0">
          <h1 className="rise m-0 font-display text-[clamp(3rem,0.9rem+4.4vw,5.5rem)]/[0.95] font-medium tracking-[-0.045em]">
            <span className="block whitespace-nowrap">What&apos;s cheap</span>
            <span className="block">today?</span>
          </h1>
          <p className="mt-6 mb-0 max-w-[34ch] text-lead text-on-forest-soft">
            The lowest prices from {live.length}{" "}
            {live.length === 1 ? "shop" : "shops"} across Nepal, biggest cuts
            first.
          </p>
          <Form action="/deals" role="search" className="mt-8 max-w-[560px]">
            <label htmlFor="q" className="sr-only">
              What do you want to buy?
            </label>
            <div className="flex flex-wrap gap-2 rounded-2xl bg-surface p-1.5 focus-within:outline-3 focus-within:outline-offset-2 focus-within:outline-mustard">
              <span className="flex min-w-0 flex-[1_1_220px] items-center gap-2.5 pl-3 text-muted">
                <SearchIcon />
                <input
                  id="q"
                  name="q"
                  type="search"
                  maxLength={100}
                  placeholder="Running shoes, rice, earbuds…"
                  className="h-12 min-w-0 flex-1 border-0 bg-transparent text-[17px] text-ink outline-none"
                />
              </span>
              <button
                type="submit"
                className="btn gobtn min-h-12 flex-[1_1_auto] rounded-xl border-0 bg-green px-6 font-display text-[17px] font-semibold text-surface sm:flex-none"
              >
                Find best price
              </button>
            </div>
          </Form>
          {popular.length > 0 ? (
            <div className="mt-5 flex flex-wrap items-center gap-2 text-sm">
              <span className="mr-1 text-on-forest-label">People search:</span>
              {popular.map((p) => (
                <Link
                  key={p}
                  href={`/deals?q=${encodeURIComponent(p)}`}
                  className="btn navlink inline-flex min-h-9 items-center rounded-full border border-forest-line px-3.5 font-medium text-on-forest no-underline"
                >
                  {p}
                </Link>
              ))}
            </div>
          ) : null}
        </div>

        {lead ? (
          <div className="relative min-w-0 lg:min-h-[620px]">
            <div className="ml-auto w-full max-w-[360px]">
              <Receipt deals={top.slice(0, 5)} />
            </div>
            <div className="mt-[-3rem] flex justify-center sm:absolute sm:bottom-0 sm:left-0 sm:mt-0 lg:-bottom-6 lg:-left-10">
              <SwingTag deal={lead} />
            </div>
          </div>
        ) : null}
      </div>

      {live.length > 0 ? (
        <div className="relative border-t border-forest-rule">
          <div className="mx-auto flex max-w-content flex-wrap items-baseline gap-x-6 gap-y-2 px-4 py-4 sm:px-8 lg:px-16">
            <span className="flex-none text-sm text-on-forest-label">
              Prices from
            </span>
            <ul className="m-0 flex list-none flex-wrap gap-x-7 gap-y-2 p-0">
              {live.map((s) => (
                <li
                  key={s.slug}
                  className="flex flex-none items-baseline gap-1.5 whitespace-nowrap"
                >
                  <b className="font-display text-base font-semibold">
                    {s.name}
                  </b>
                  <span className="text-sm text-on-forest-label tabular-nums">
                    {s.deal_count} {s.deal_count === 1 ? "offer" : "offers"}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      ) : null}
    </section>
  );
}
