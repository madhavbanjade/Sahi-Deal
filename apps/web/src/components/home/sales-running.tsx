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
      className="relative mt-20 scroll-mt-28 overflow-hidden rounded-[22px] bg-sale-bg text-white"
    >
      <div
        aria-hidden="true"
        className="absolute inset-0 bg-[repeating-linear-gradient(135deg,#ffffff_0_2px,transparent_2px_22px)] opacity-[0.06]"
      />
      <div className="relative flex flex-wrap gap-x-12 gap-y-8 px-6 py-11 sm:px-12">
        <div className="min-w-0 flex-[1_1_360px]">
          <p className="m-0 inline-flex items-center gap-2 text-[15px] font-medium text-mustard">
            <span className="pulse h-2 w-2 rounded-full bg-mustard" />
            Sales running now
          </p>
          <h2
            id="sales-title"
            className="mt-2 mb-0 font-display text-[clamp(30px,3.4vw,42px)]/[1.08] font-medium tracking-[-0.01em]"
          >
            Every sale event, in one place.
          </h2>
          <p className="mt-2.5 mb-0 max-w-[44ch] leading-[1.55] text-sale-text">
            Shops run sales all year: festivals, year-end clearances, weekend
            food deals. Pick one to see its best offers.
          </p>
          <div
            role="tablist"
            aria-label="Sale events"
            className="mt-[22px] flex flex-col gap-2"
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
                  className={`salerow flex min-h-16 w-full items-center justify-between gap-3 rounded-[14px] border px-4 py-2.5 text-white ${
                    on
                      ? "border-mustard bg-sale-row"
                      : "border-sale-line bg-transparent"
                  }`}
                >
                  <span className="min-w-0 text-left">
                    <span className="block font-display text-lg font-medium">
                      {e.name}
                    </span>
                    <span className="mt-0.5 block text-[13px] text-sale-muted">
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
          className="flex min-w-0 flex-[1_1_380px] flex-col justify-center"
        >
          <span className="text-[13px] text-sale-muted">
            Top offers in {sale.name}
          </span>
          <ol className="mt-2.5 mb-0 list-none overflow-hidden rounded-2xl bg-white p-0 text-ink">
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
                    <span className="text-[13px] text-muted">
                      {b.store.name}
                    </span>
                  </span>
                  <span className="text-right">
                    <span className="block font-display text-lg font-semibold tabular-nums">
                      {formatNpr(b.discounted_price)}
                    </span>
                    <span className="text-[13px] font-semibold text-rust">
                      {formatPct(b.discount_pct)} off
                    </span>
                  </span>
                </Link>
              </li>
            ))}
          </ol>
          <Link
            href={`/deals?sale=${sale.slug}`}
            className="bflink mt-4 inline-flex items-center gap-2 font-display text-base font-semibold text-mustard no-underline"
          >
            See all {sale.name} offers
            <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true">
              <path
                d="M5 12h14M13 6l6 6-6 6"
                fill="none"
                stroke="currentColor"
                strokeWidth={2}
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
          </Link>
        </div>
      </div>
    </section>
  );
}
