"use client";

import Image from "next/image";
import Link from "next/link";
import { useRef, useState } from "react";

import { daysLeft } from "@/components/deals/ends-chip";
import type { Schemas } from "@/lib/api";
import { formatNpr, formatPct } from "@/lib/format";

const TINTS = ["bg-tint-1", "bg-tint-2", "bg-tint-3"];

function ends(endsAt: string): { text: string; tone: string } {
  const d = daysLeft(endsAt);
  const text =
    d <= 0 ? "Ends today" : d === 1 ? "Ends in 1 day" : `Ends in ${d} days`;
  const tone =
    d <= 0
      ? "bg-sale-red-bg text-sale-red"
      : d <= 2
        ? "bg-sale-amber-bg text-mustard"
        : "bg-sale-green-bg text-sale-green";
  return { text, tone };
}

/** "Sales running now": a tab per running sale event and its top three offers. */
export function SalesRunning({
  events,
}: {
  events: Schemas["SaleEventResponse"][];
}) {
  const [pick, setPick] = useState(0);
  const tabs = useRef<(HTMLButtonElement | null)[]>([]);
  const sale = events[pick];
  if (!sale) return null;

  function onKey(e: React.KeyboardEvent, i: number) {
    const move = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[
      e.key
    ];
    if (!move) return;
    e.preventDefault();
    const next = (i + move + events.length) % events.length;
    setPick(next);
    tabs.current[next]?.focus();
  }

  return (
    <section
      id="sales"
      aria-labelledby="sales-title"
      className="scroll-mt-20 bg-sale-bg py-24 text-on-forest lg:py-32"
    >
      <div className="mx-auto grid max-w-content gap-x-16 gap-y-10 px-4 sm:px-8 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] lg:px-16">
        <div className="min-w-0">
          <h2
            id="sales-title"
            className="m-0 max-w-[14ch] font-display text-section font-medium"
          >
            Sales running now
          </h2>
          <p className="mt-4 mb-0 max-w-[40ch] text-lg/[1.55] text-sale-text">
            Shops run sales all year: festivals, year-end clearances, weekend
            food deals. Pick one to see its best offers.
          </p>
          <div
            role="tablist"
            aria-label="Sale events"
            className="mt-8 flex flex-col gap-2"
          >
            {events.map((e, i) => {
              const on = i === pick;
              const chip = ends(e.ends_at);
              return (
                <button
                  key={e.slug}
                  ref={(el) => {
                    tabs.current[i] = el;
                  }}
                  type="button"
                  role="tab"
                  id={`sale-tab-${e.slug}`}
                  aria-selected={on}
                  aria-controls="sale-panel"
                  tabIndex={on ? 0 : -1}
                  onClick={() => setPick(i)}
                  onKeyDown={(ev) => onKey(ev, i)}
                  className={`salerow flex min-h-16 w-full items-center justify-between gap-3 rounded-[14px] border px-4 py-2.5 text-on-forest ${
                    on
                      ? "border-mustard bg-sale-row"
                      : "border-sale-line bg-transparent"
                  }`}
                >
                  <span className="min-w-0 text-left">
                    <span className="block font-display text-lg font-medium">
                      {e.name}
                    </span>
                    <span className="mt-0.5 block text-sm text-sale-muted">
                      {e.store_count} {e.store_count === 1 ? "shop" : "shops"},{" "}
                      {e.deal_count} {e.deal_count === 1 ? "offer" : "offers"}
                    </span>
                  </span>
                  <span
                    suppressHydrationWarning
                    className={`flex-none rounded-full px-2.5 py-1 text-xs font-semibold ${chip.tone}`}
                  >
                    {chip.text}
                  </span>
                </button>
              );
            })}
          </div>
        </div>
        <div
          role="tabpanel"
          id="sale-panel"
          aria-labelledby={`sale-tab-${sale.slug}`}
          className="flex min-w-0 flex-col justify-center"
        >
          <span className="text-sm text-sale-muted">
            Top offers in {sale.name}
          </span>
          <ol className="mt-3 mb-0 list-none overflow-hidden rounded-2xl bg-surface p-0 text-ink">
            {sale.top_offers.map((b, i) => (
              <li key={b.id}>
                <Link
                  href={`/deals/${b.id}`}
                  className="bfrow grid grid-cols-[54px_minmax(0,1fr)_auto] items-center gap-3.5 border-b border-line px-[18px] py-3.5 text-ink no-underline"
                >
                  <span
                    className={`relative h-[54px] w-[54px] overflow-hidden rounded-[10px] ${TINTS[i % 3]}`}
                  >
                    {b.image_url ? (
                      <Image
                        src={b.image_url}
                        alt=""
                        fill
                        sizes="54px"
                        className="object-contain p-1 mix-blend-multiply"
                      />
                    ) : null}
                  </span>
                  <span className="min-w-0">
                    <span className="block truncate font-semibold">
                      {b.name}
                    </span>
                    <span className="text-sm text-muted">{b.store.name}</span>
                  </span>
                  <span className="text-right">
                    <span className="block font-display text-lg font-semibold tabular-nums">
                      {formatNpr(b.discounted_price)}
                    </span>
                    <span className="text-sm font-semibold text-rust tabular-nums">
                      {formatPct(b.discount_pct)} off
                    </span>
                  </span>
                </Link>
              </li>
            ))}
          </ol>
          <Link
            href={`/deals?sale=${sale.slug}`}
            className="ulink mt-5 inline-flex items-center gap-2 self-start font-display text-base font-semibold text-mustard no-underline"
          >
            See all {sale.name} offers
          </Link>
        </div>
      </div>
    </section>
  );
}
