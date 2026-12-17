"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import { DealCard } from "@/components/deals/deal-card";
import type { Schemas } from "@/lib/api";
import { formatCount } from "@/lib/format";

export type ExplorerCategory = Schemas["CategoryStatsResponse"] & {
  blurb: string;
  deals: Schemas["DealResponse"][];
};

/** Counts up to `to` over 1.6 s (ease-out cubic), or shows it at once with reduced motion. */
function useCountUp(to: number): number {
  const [k, setK] = useState(0);
  useEffect(() => {
    const reduce = window.matchMedia(
      "(prefers-reduced-motion: reduce)",
    ).matches;
    const start = performance.now();
    let raf = 0;
    const step = (now: number) => {
      const t = reduce ? 1 : Math.min(1, (now - start) / 1600);
      setK(1 - Math.pow(1 - t, 3));
      if (t < 1) raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, []);
  return Math.round(to * k);
}

const STEP = 6;

/** "What are you looking for?": a tab per category with its numbers and its deals, four at a time. */
export function CategoryExplorer({
  categories,
}: {
  categories: ExplorerCategory[];
}) {
  const [active, setActive] = useState(0);
  const [shown, setShown] = useState(STEP);
  const tabs = useRef<(HTMLButtonElement | null)[]>([]);
  const cur = categories[active];
  const count = useCountUp(cur?.deal_count ?? 0);
  if (!cur) return null;

  function pick(i: number) {
    setActive(i);
    setShown(STEP);
  }

  function onKey(e: React.KeyboardEvent, i: number) {
    const move = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
    if (!move) return;
    const next = (i + move + categories.length) % categories.length;
    pick(next);
    tabs.current[next]?.focus();
  }

  return (
    <section aria-labelledby="cat-title" className="py-24 lg:py-32">
      <div className="mx-auto max-w-content px-4 sm:px-8 lg:px-16">
        <div className="flex flex-wrap items-end justify-between gap-x-12 gap-y-6">
          <h2
            id="cat-title"
            className="m-0 max-w-[16ch] font-display text-section font-medium"
          >
            What are you looking for?
          </h2>
          <div
            role="tablist"
            aria-label="Categories"
            className="flex flex-wrap gap-2"
          >
            {categories.map((c, i) => {
              const on = i === active;
              return (
                <button
                  key={c.slug}
                  ref={(el) => {
                    tabs.current[i] = el;
                  }}
                  type="button"
                  role="tab"
                  id={`cat-tab-${c.slug}`}
                  aria-selected={on}
                  aria-controls="cat-panel"
                  tabIndex={on ? 0 : -1}
                  onClick={() => pick(i)}
                  onKeyDown={(e) => onKey(e, i)}
                  className={`tab inline-flex min-h-11 items-center gap-2 rounded-full border px-4 font-display text-base font-medium ${
                    on
                      ? "border-ink bg-ink text-surface"
                      : "border-chip-line bg-surface text-muted hover:border-ink"
                  }`}
                >
                  {c.name}
                  <span className="font-sans text-sm opacity-75 tabular-nums">
                    {formatCount(c.deal_count)}
                  </span>
                </button>
              );
            })}
          </div>
        </div>
        <div
          role="tabpanel"
          id="cat-panel"
          aria-labelledby={`cat-tab-${cur.slug}`}
          className="mt-12 grid gap-x-12 gap-y-10 border-t-[1.5px] border-ink pt-8 lg:grid-cols-[minmax(0,3fr)_minmax(0,9fr)]"
        >
          <div className="min-w-0">
            <span className="block font-display text-title font-medium">
              {cur.name}
            </span>
            <span className="mt-1.5 block text-muted">{cur.blurb}</span>
            {cur.avg_discount !== null ? (
              <p className="mt-8 mb-0">
                <span className="block font-display text-[clamp(3.5rem,2.5rem+3vw,5.5rem)]/none font-medium tracking-[-0.04em] text-rust tabular-nums">
                  {Math.round(Number(cur.avg_discount))}%
                </span>
                <span className="mt-2 block text-sm text-muted">
                  average saving in {cur.name}
                </span>
              </p>
            ) : null}
            <dl className="mt-8 mb-0 grid grid-cols-2 border-t border-line pt-4">
              <div>
                <dt className="text-sm text-muted">Offers</dt>
                <dd className="m-0 font-display text-2xl font-semibold tabular-nums">
                  {formatCount(count)}
                </dd>
              </div>
              <div className="border-l border-line pl-4">
                <dt className="text-sm text-muted">Shops</dt>
                <dd className="m-0 font-display text-2xl font-semibold tabular-nums">
                  {cur.store_count}
                </dd>
              </div>
            </dl>
            <Link
              href={`/deals?category=${cur.slug}`}
              className="ulink mt-8 inline-block font-display font-semibold text-green-hi no-underline"
            >
              See all {cur.name} offers
            </Link>
          </div>
          <div className="min-w-0">
            {cur.deals.length === 0 ? (
              <p className="m-0 text-muted">No {cur.name} offers right now.</p>
            ) : (
              <ul
                key={cur.slug}
                className="m-0 grid list-none grid-cols-[repeat(auto-fill,minmax(min(100%,220px),1fr))] gap-5 p-0"
              >
                {cur.deals.slice(0, shown).map((d, i) => (
                  <DealCard key={d.id} deal={d} index={i} />
                ))}
              </ul>
            )}
            {shown < cur.deals.length ? (
              <button
                type="button"
                onClick={() => setShown((n) => n + STEP)}
                className="btn morebtn mt-8 inline-flex min-h-12 items-center rounded-full border-[1.5px] border-ink bg-transparent px-7 font-display text-base font-semibold text-ink"
              >
                Show more {cur.name} offers
              </button>
            ) : null}
          </div>
        </div>
      </div>
    </section>
  );
}
