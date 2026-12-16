"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import { ProductShot } from "@/components/deals/product-shot";
import type { Schemas } from "@/lib/api";
import { formatCount, formatNpr } from "@/lib/format";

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

const STEP = 4;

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
    <section className="pt-[72px]">
      <h2 className="m-0 font-display text-4xl/[1.1] font-medium tracking-[-0.01em]">
        What are you looking for?
      </h2>
      <div
        role="tablist"
        aria-label="Categories"
        className="mt-5 flex flex-wrap items-end gap-x-7 gap-y-1 border-b border-line"
      >
        {categories.map((c, i) => (
          <button
            key={c.slug}
            ref={(el) => {
              tabs.current[i] = el;
            }}
            type="button"
            role="tab"
            id={`cat-tab-${c.slug}`}
            aria-selected={i === active}
            aria-controls="cat-panel"
            tabIndex={i === active ? 0 : -1}
            onClick={() => pick(i)}
            onKeyDown={(e) => onKey(e, i)}
            className={`cattab -mb-px min-h-12 border-0 border-b-[3px] bg-transparent p-0 font-display text-lg font-medium ${
              i === active
                ? "border-ink text-ink"
                : "border-transparent text-muted"
            }`}
          >
            {c.name}{" "}
            <span className="font-sans text-[13px] font-medium text-muted tabular-nums">
              {formatCount(c.deal_count)}
            </span>
          </button>
        ))}
      </div>
      <div
        role="tabpanel"
        id="cat-panel"
        aria-labelledby={`cat-tab-${cur.slug}`}
        className="flex flex-wrap gap-x-12 gap-y-7 pt-7"
      >
        <div className="max-w-[300px] flex-[1_1_240px]">
          <span className="block font-display text-[28px]/[1.1] font-medium">
            {cur.name}
          </span>
          <span className="mt-1.5 block text-[15px] text-muted">
            {cur.blurb}
          </span>
          <dl className="mt-5 mb-0 grid grid-cols-[auto_1fr] gap-x-4 gap-y-2 text-[15px]">
            <dt className="text-muted">Offers</dt>
            <dd className="m-0 font-semibold tabular-nums">
              {formatCount(count)}
            </dd>
            <dt className="text-muted">Shops</dt>
            <dd className="m-0 font-semibold">{cur.store_count}</dd>
            <dt className="text-muted">Avg. saving</dt>
            <dd className="m-0 font-semibold">
              {cur.avg_discount === null
                ? "–"
                : `${Math.round(Number(cur.avg_discount))}%`}
            </dd>
          </dl>
          <Link
            href={`/deals?category=${cur.slug}`}
            className="textlink mt-5 inline-block font-semibold text-ink decoration-orange decoration-2 underline-offset-[6px]"
          >
            See all {cur.name} offers
          </Link>
        </div>
        <div className="min-w-0 flex-[999_1_560px]">
          <ul className="m-0 grid list-none grid-cols-[repeat(auto-fill,minmax(min(100%,190px),1fr))] gap-5 p-0">
            {cur.deals.length === 0 ? (
              <li className="text-muted">No {cur.name} offers right now.</li>
            ) : (
              cur.deals.slice(0, shown).map((d, i) => (
                <li key={d.id}>
                  <Link
                    href={`/deals/${d.id}`}
                    className="peek block text-ink no-underline"
                  >
                    <ProductShot
                      src={d.image_url}
                      alt=""
                      index={i}
                      sizes="(min-width: 1200px) 220px, 45vw"
                    />
                    <span className="mt-2.5 block text-[13px] text-muted">
                      {d.store.name}
                    </span>
                    <span className="peekname mt-0.5 line-clamp-2 text-[15px]/[1.35] font-medium">
                      {d.name}
                    </span>
                    <span className="mt-1 flex items-baseline gap-2">
                      <span className="font-display text-lg font-semibold tabular-nums">
                        {formatNpr(d.discounted_price)}
                      </span>
                      <s className="text-[13px] text-muted">
                        {formatNpr(d.original_price)}
                      </s>
                    </span>
                  </Link>
                </li>
              ))
            )}
          </ul>
          {shown < cur.deals.length ? (
            <button
              type="button"
              onClick={() => setShown((n) => n + STEP)}
              className="btn morebtn mt-6 inline-flex min-h-12 items-center rounded-full border-[1.5px] border-ink bg-transparent px-7 font-display text-base font-semibold text-ink"
            >
              Show more {cur.name} offers
            </button>
          ) : null}
        </div>
      </div>
    </section>
  );
}
