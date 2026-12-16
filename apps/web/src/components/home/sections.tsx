import Link from "next/link";

import { EndsChip } from "@/components/deals/ends-chip";
import { ProductShot } from "@/components/deals/product-shot";
import type { Schemas } from "@/lib/api";
import { formatNpr, formatPct } from "@/lib/format";

type Deal = Schemas["DealResponse"];

function SectionHead({
  title,
  lead,
  href,
  link,
}: {
  title: string;
  lead: string;
  href: string;
  link: string;
}) {
  return (
    <div className="mb-[22px] flex flex-wrap items-end justify-between gap-3">
      <div>
        <h2 className="m-0 font-display text-[32px] font-medium tracking-[-0.025em]">
          {title}
        </h2>
        <p className="mt-1.5 mb-0 text-muted">{lead}</p>
      </div>
      <Link href={href} className="text-[15px] font-semibold text-green">
        {link}
      </Link>
    </div>
  );
}

/** "Compare prices in one look": one product's offers across shops, cheapest first. */
export function CompareBlock({
  compare,
}: {
  compare: Schemas["CompareResponse"];
}) {
  const first = compare.offers[0];
  const shops = compare.offers.length;
  return (
    <section className="pt-[72px]">
      <SectionHead
        title="Compare prices in one look"
        lead="Same product, every store. The cheapest is at the top."
        href="/compare"
        link="Compare another product"
      />
      <div className="flex flex-wrap overflow-hidden rounded-2xl border border-line bg-surface">
        <div className="flex flex-[1_1_280px] flex-col gap-2 border-line p-6 min-[820px]:border-r">
          <ProductShot
            src={first?.image_url ?? null}
            alt=""
            index={2}
            sizes="(min-width: 820px) 360px, 90vw"
            className="mb-3 aspect-[4/3] rounded-xl"
          />
          <span className="text-sm text-muted">{compare.category.name}</span>
          <span className="font-display text-[22px]/[1.2] font-bold">
            {compare.name}
          </span>
          <span className="text-sm text-muted">
            Found in {shops} {shops === 1 ? "store" : "stores"}
          </span>
        </div>
        <ol className="m-0 flex-[999_1_520px] list-none px-6 py-2">
          {compare.offers.map((o, i) => (
            <li
              key={o.id}
              className="row flex flex-wrap items-center gap-4 border-b border-line py-[18px] last:border-b-0"
              style={{ animationDelay: `${i * 90 + 150}ms` }}
            >
              <span className="flex flex-[1_1_140px] flex-col gap-1">
                <span className="font-semibold">{o.store.name}</span>
                {i === 0 ? (
                  <span className="self-start rounded-full bg-mint px-2 py-0.5 text-xs font-semibold text-green-hi">
                    Lowest price
                  </span>
                ) : null}
              </span>
              <span className="flex min-w-24 flex-col">
                <span className="font-display text-xl font-bold tabular-nums">
                  {formatNpr(o.discounted_price)}
                </span>
                {Number(o.discount_pct) > 0 ? (
                  <s className="text-[13px] text-muted">
                    {formatNpr(o.original_price)}
                  </s>
                ) : (
                  <span className="text-[13px] text-muted">Regular price</span>
                )}
              </span>
              {o.ends_at ? <EndsChip endsAt={o.ends_at} size="md" /> : null}
              <a
                href={o.product_url}
                target="_blank"
                rel="noopener noreferrer"
                className="btn btn-o inline-flex min-h-11 items-center rounded-[10px] border border-ink px-4 text-sm font-semibold no-underline"
              >
                Go to store
              </a>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}

/** "Ending soon": offers with the nearest end dates. */
export function EndingSoon({ deals }: { deals: Deal[] }) {
  return (
    <section className="pt-[72px]">
      <SectionHead
        title="Ending soon"
        lead="Grab these before the offer runs out."
        href="/deals?sort=ending_soon"
        link="See all offers"
      />
      <div className="grid grid-cols-[repeat(auto-fill,minmax(min(100%,250px),1fr))] gap-[18px]">
        {deals.map((d, i) => (
          <article
            key={d.id}
            className="lift rise flex min-w-0 flex-col overflow-hidden rounded-[14px] border border-line bg-surface"
            style={{ animationDelay: `${i * 60}ms` }}
          >
            <div className="relative">
              <ProductShot
                src={d.image_url}
                alt=""
                index={i}
                sizes="(min-width: 1200px) 280px, (min-width: 640px) 45vw, 90vw"
                className="aspect-[4/3] rounded-none"
              />
              <span className="absolute top-3 left-3 rounded-full bg-mustard px-2.5 py-[5px] font-display text-sm font-bold text-mustard-ink">
                {formatPct(d.discount_pct)} off
              </span>
              <EndsChip
                endsAt={d.ends_at}
                size="md"
                className="absolute top-3 right-3"
              />
            </div>
            <div className="flex flex-1 flex-col gap-1.5 p-4">
              <span className="flex items-center gap-1.5 text-[13px] font-medium text-green-hi">
                <svg
                  width="13"
                  height="13"
                  viewBox="0 0 24 24"
                  aria-hidden="true"
                >
                  <path
                    d="M5 12l5 5L20 7"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth={3}
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                </svg>
                {d.store.name}, verified
              </span>
              <span className="text-base font-semibold">{d.name}</span>
              <span className="mt-auto flex items-baseline gap-2">
                <span className="font-display text-[22px] font-bold tabular-nums">
                  {formatNpr(d.discounted_price)}
                </span>
                <s className="text-sm text-muted">
                  {formatNpr(d.original_price)}
                </s>
              </span>
              <Link
                href={`/deals/${d.id}`}
                className="btn btn-g mt-2 flex min-h-[46px] items-center justify-center rounded-[10px] bg-green font-display text-base font-bold text-white no-underline"
              >
                View offer
              </Link>
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}

const stepNo =
  "font-display text-[64px]/none font-medium text-rust tabular-nums";
const stepTitle = "mt-3.5 mb-1.5 font-display text-[22px] font-medium";
const stepText = "m-0 leading-[1.55] text-muted";

/** "How Sahi Deal works", illustrated with a real search and a real comparison. */
export function HowItWorks({ term, offers }: { term: string; offers: Deal[] }) {
  const best = offers[0];
  return (
    <section
      id="how-it-works"
      aria-labelledby="how-title"
      className="scroll-mt-6 pt-[88px] pb-24"
    >
      <h2
        id="how-title"
        className="m-0 font-display text-4xl/[1.1] font-medium tracking-[-0.01em]"
      >
        How Sahi Deal works
      </h2>
      <p className="mt-2.5 mb-0 text-muted">Three steps, about a minute.</p>
      <ol className="mt-9 mb-0 grid list-none grid-cols-[repeat(auto-fit,minmax(min(100%,300px),1fr))] gap-10 border-t-[1.5px] border-ink p-0">
        <li className="pt-[22px]">
          <span className={stepNo}>01</span>
          <h3 className={stepTitle}>Search what you want</h3>
          <p className={stepText}>Type a product name, or pick a category.</p>
          <div
            aria-hidden="true"
            className="mt-[18px] flex h-[46px] items-center gap-2.5 rounded-xl border border-line bg-white px-3.5 text-[15px] text-muted"
          >
            <svg width="16" height="16" viewBox="0 0 24 24">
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
            <span className="text-ink">{term}</span>
            <span className="caret h-[18px] w-0.5 bg-ink" />
          </div>
        </li>
        <li className="pt-[22px]">
          <span className={stepNo}>02</span>
          <h3 className={stepTitle}>See the lowest price</h3>
          <p className={stepText}>
            Every shop&apos;s offer, cheapest first, with the days left.
          </p>
          {offers.length > 0 ? (
            <div
              aria-hidden="true"
              className="mt-[18px] overflow-hidden rounded-xl border border-line bg-white text-sm"
            >
              {offers.slice(0, 3).map((o, i) => (
                <div
                  key={o.id}
                  className={`flex justify-between px-3.5 py-[9px] ${
                    i === 0
                      ? "bg-mustard-soft font-semibold"
                      : "border-t border-line text-muted"
                  }`}
                >
                  <span>{o.store.name}</span>
                  <span>{formatNpr(o.discounted_price)}</span>
                </div>
              ))}
            </div>
          ) : null}
        </li>
        <li className="pt-[22px]">
          <span className={stepNo}>03</span>
          <h3 className={stepTitle}>Buy from the shop</h3>
          <p className={stepText}>
            Tap Go to store and pay on the shop&apos;s own website. We never
            take a cut of your price.
          </p>
          {best ? (
            <div
              aria-hidden="true"
              className="mt-[18px] flex items-center justify-between gap-3 rounded-xl border border-line bg-white py-2.5 pr-2.5 pl-3.5 text-sm"
            >
              <span>
                <b className="font-semibold">
                  {formatNpr(best.discounted_price)}
                </b>{" "}
                <span className="text-muted">at {best.store.name}</span>
              </span>
              <span className="rounded-[9px] bg-green px-3.5 py-2 font-display text-sm font-semibold text-white">
                Go to store
              </span>
            </div>
          ) : null}
        </li>
      </ol>
    </section>
  );
}
