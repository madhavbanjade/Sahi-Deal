import Link from "next/link";

import { DealCard } from "@/components/deals/deal-card";
import { EndsChip } from "@/components/deals/ends-chip";
import { ProductShot } from "@/components/deals/product-shot";
import type { Schemas } from "@/lib/api";
import { formatNpr } from "@/lib/format";

type Deal = Schemas["DealResponse"];

export const wrap = "mx-auto max-w-content px-4 sm:px-8 lg:px-16";

/** A section head: the title on the left, one line and a link on the right, baselines aligned. */
function SectionHead({
  id,
  title,
  lead,
  href,
  link,
}: {
  id?: string;
  title: string;
  lead: string;
  href?: string;
  link?: string;
}) {
  return (
    <div className="mb-10 grid items-end gap-x-16 gap-y-4 lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]">
      <h2
        id={id}
        className="m-0 max-w-[18ch] font-display text-section font-medium"
      >
        {title}
      </h2>
      <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-2">
        <p className="m-0 max-w-[40ch] text-lg/[1.5] text-muted">{lead}</p>
        {href && link ? (
          <Link
            href={href}
            className="ulink font-display text-base font-semibold text-green-hi no-underline"
          >
            {link}
          </Link>
        ) : null}
      </div>
    </div>
  );
}

/**
 * "Same product, every shop": one product's offers across shops, cheapest first, each with a bar
 * as long as its price against the dearest, so the gap reads before the numbers do.
 */
export function CompareBlock({
  compare,
}: {
  compare: Schemas["CompareResponse"];
}) {
  const first = compare.offers[0];
  const shops = compare.offers.length;
  const max = Math.max(
    ...compare.offers.map((o) => Number(o.discounted_price)),
  );
  return (
    <section aria-labelledby="cmp-title" className="py-24 lg:py-36">
      <div className={wrap}>
        <SectionHead
          id="cmp-title"
          title="Same product, every shop"
          lead="The cheapest is at the top. The bar is the price."
          href="/compare"
          link="Compare another product"
        />
        <div className="grid gap-x-16 gap-y-10 lg:grid-cols-[minmax(0,4fr)_minmax(0,8fr)] lg:items-center">
          <div className="flex min-w-0 flex-col gap-2">
            <ProductShot
              src={first?.image_url ?? null}
              alt=""
              index={2}
              sizes="(min-width: 1024px) 400px, 90vw"
              className="mb-3 aspect-[4/3] rounded-2xl"
            />
            <span className="text-sm text-muted">{compare.category.name}</span>
            <span className="font-display text-title font-medium">
              {compare.name}
            </span>
            <span className="text-sm text-muted">
              Found in {shops} {shops === 1 ? "store" : "stores"}
            </span>
          </div>
          <ol className="m-0 list-none border-t-[1.5px] border-ink p-0">
            {compare.offers.map((o, i) => {
              const best = i === 0;
              return (
                <li
                  key={o.id}
                  className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-6 gap-y-3 border-b border-line py-5 sm:grid-cols-[minmax(0,10rem)_minmax(0,1fr)_auto]"
                >
                  <span className="flex flex-col gap-1">
                    <span className="font-display text-lg font-semibold">
                      {o.store.name}
                    </span>
                    {best ? (
                      <span className="self-start rounded-full bg-mint px-2 py-0.5 text-sm font-semibold text-green-hi">
                        Lowest price
                      </span>
                    ) : o.ends_at ? (
                      <EndsChip endsAt={o.ends_at} />
                    ) : null}
                  </span>
                  <span className="order-last col-span-2 flex min-w-0 items-center gap-4 sm:order-none sm:col-span-1">
                    <span
                      aria-hidden="true"
                      className="h-3 min-w-0 flex-1 overflow-hidden rounded-full bg-paper-2"
                    >
                      <span
                        className={`bar block h-full rounded-full ${best ? "bg-mustard" : "bg-sand-dark"}`}
                        style={
                          {
                            width: `${(Number(o.discounted_price) / max) * 100}%`,
                            "--i": i,
                          } as React.CSSProperties
                        }
                      />
                    </span>
                    <span className="flex min-w-24 flex-col text-right">
                      <span className="font-display text-xl font-semibold tabular-nums">
                        {formatNpr(o.discounted_price)}
                      </span>
                      {Number(o.discount_pct) > 0 ? (
                        <s className="text-sm text-muted tabular-nums">
                          {formatNpr(o.original_price)}
                        </s>
                      ) : (
                        <span className="text-sm text-muted">
                          Regular price
                        </span>
                      )}
                    </span>
                  </span>
                  <a
                    href={o.product_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className={`btn inline-flex min-h-11 items-center justify-self-end rounded-xl border px-4 font-display text-sm font-semibold no-underline ${
                      best
                        ? "gobtn border-green bg-green text-surface"
                        : "morebtn border-ink text-ink"
                    }`}
                  >
                    Go to store
                  </a>
                </li>
              );
            })}
          </ol>
        </div>
      </div>
    </section>
  );
}

/** A rail of offers, the next one cut by the edge: "Ending soon", "Biggest discounts", "New today". */
export function OfferRail({
  id,
  title,
  lead,
  href,
  link,
  deals,
  tinted,
}: {
  id: string;
  title: string;
  lead: string;
  href: string;
  link: string;
  deals: Deal[];
  tinted?: boolean;
}) {
  return (
    <section
      aria-labelledby={id}
      className={`py-24 ${tinted ? "border-y border-line bg-paper-2" : ""}`}
    >
      <div className={wrap}>
        <SectionHead
          id={id}
          title={title}
          lead={lead}
          href={href}
          link={link}
        />
      </div>
      <div className="mx-auto max-w-content">
        <ul
          tabIndex={0}
          aria-labelledby={id}
          className="m-0 grid snap-x snap-mandatory auto-cols-[minmax(240px,280px)] grid-flow-col gap-5 overflow-x-auto px-4 pt-1 pb-6 sm:px-8 lg:px-16 [&>li]:snap-start"
        >
          {deals.map((d, i) => (
            <DealCard key={d.id} deal={d} index={i} />
          ))}
        </ul>
      </div>
    </section>
  );
}

const stepTitle = "m-0 font-display text-title font-medium";
const stepText = "mt-2 mb-0 max-w-[36ch] leading-[1.55] text-muted";

/** "How Sahi Deal works", as three rows, each shown with a real search or a real comparison. */
export function HowItWorks({ term, offers }: { term: string; offers: Deal[] }) {
  const best = offers[0];
  return (
    <section
      id="how-it-works"
      aria-labelledby="how-title"
      className="scroll-mt-24 py-24 lg:py-32"
    >
      <div className={wrap}>
        <SectionHead
          id="how-title"
          title="How Sahi Deal works"
          lead="Three steps, about a minute."
        />
        <ol className="m-0 list-none border-t-[1.5px] border-ink p-0 [counter-reset:step]">
          <li className="grid gap-x-16 gap-y-5 border-b border-line py-8 [counter-increment:step] before:font-display before:text-5xl/none before:font-medium before:text-rust before:content-[counter(step)] lg:grid-cols-[5rem_minmax(0,5fr)_minmax(0,6fr)] lg:items-center">
            <div>
              <h3 className={stepTitle}>Search what you want</h3>
              <p className={stepText}>
                Type a product name, or pick a category.
              </p>
            </div>
            <div
              aria-hidden="true"
              className="flex h-14 max-w-[440px] items-center gap-2.5 rounded-2xl border-[1.5px] border-ink bg-surface px-4 text-[17px] text-muted"
            >
              <svg width="18" height="18" viewBox="0 0 24 24">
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
            </div>
          </li>
          <li className="grid gap-x-16 gap-y-5 border-b border-line py-8 [counter-increment:step] before:font-display before:text-5xl/none before:font-medium before:text-rust before:content-[counter(step)] lg:grid-cols-[5rem_minmax(0,5fr)_minmax(0,6fr)] lg:items-center">
            <div>
              <h3 className={stepTitle}>See the lowest price</h3>
              <p className={stepText}>
                Every shop&apos;s offer, cheapest first, with the days left.
              </p>
            </div>
            {offers.length > 0 ? (
              <div
                aria-hidden="true"
                className="max-w-[440px] overflow-hidden rounded-2xl border border-line bg-surface text-[15px]"
              >
                {offers.slice(0, 3).map((o, i) => (
                  <div
                    key={o.id}
                    className={`flex justify-between gap-4 px-4 py-2.5 ${
                      i === 0
                        ? "bg-mustard-soft font-semibold"
                        : "border-t border-line text-muted"
                    }`}
                  >
                    <span className="truncate">{o.store.name}</span>
                    <span className="tabular-nums">
                      {formatNpr(o.discounted_price)}
                    </span>
                  </div>
                ))}
              </div>
            ) : (
              <span />
            )}
          </li>
          <li className="grid gap-x-16 gap-y-5 border-b border-line py-8 [counter-increment:step] before:font-display before:text-5xl/none before:font-medium before:text-rust before:content-[counter(step)] lg:grid-cols-[5rem_minmax(0,5fr)_minmax(0,6fr)] lg:items-center">
            <div>
              <h3 className={stepTitle}>Buy from the shop</h3>
              <p className={stepText}>
                Tap Go to store and pay on the shop&apos;s own website. We never
                take a cut of your price.
              </p>
            </div>
            {best ? (
              <div
                aria-hidden="true"
                className="flex max-w-[440px] items-center justify-between gap-3 rounded-2xl border border-line bg-surface py-2.5 pr-2.5 pl-4 text-[15px]"
              >
                <span>
                  <b className="font-semibold tabular-nums">
                    {formatNpr(best.discounted_price)}
                  </b>{" "}
                  <span className="text-muted">at {best.store.name}</span>
                </span>
                <span className="rounded-xl bg-green px-4 py-2.5 font-display text-sm font-semibold text-surface">
                  Go to store
                </span>
              </div>
            ) : (
              <span />
            )}
          </li>
        </ol>
      </div>
    </section>
  );
}
