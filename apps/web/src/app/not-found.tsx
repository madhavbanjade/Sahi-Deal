import Form from "next/form";
import Link from "next/link";
import { Suspense } from "react";

import { ProductShot } from "@/components/deals/product-shot";
import { SiteShell } from "@/components/layout/site-shell";
import { getDeals } from "@/lib/deals";
import { formatNpr, formatPct } from "@/lib/format";

const ink = {
  fill: "none",
  stroke: "var(--ink)",
  strokeWidth: 2.6,
  strokeLinecap: "round",
  strokeLinejoin: "round",
} as const;
const tlink =
  "tlink text-ink underline decoration-orange decoration-2 underline-offset-[5px]";

/** The swinging "404 / price not found" tag. */
function Tag404() {
  return (
    <svg viewBox="0 0 220 260" width="220" height="260" aria-hidden="true">
      <defs>
        <filter id="sk404">
          <feTurbulence
            type="fractalNoise"
            baseFrequency="0.035"
            numOctaves="2"
            seed="7"
          />
          <feDisplacementMap in="SourceGraphic" scale="2.6" />
        </filter>
      </defs>
      <g filter="url(#sk404)" {...ink}>
        <path className="ink" d="M110 6 V40" />
      </g>
      <g className="swingtag">
        <g className="fillin">
          <path d="M60 70 L110 40 L160 70 V230 H60 Z" fill="var(--mustard)" />
          <circle cx="110" cy="72" r="9" fill="var(--cream-2)" />
        </g>
        <g filter="url(#sk404)" {...ink}>
          <path className="ink" d="M60 70 L110 40 L160 70 V230 H60 Z" />
          <circle className="ink" cx="110" cy="72" r="9" />
          <path className="ink" d="M150 214 L160 230 M60 196 L72 214" />
        </g>
        <text
          x="110"
          y="150"
          textAnchor="middle"
          fill="var(--ink)"
          className="font-display text-[54px] font-semibold"
        >
          404
        </text>
        <text
          x="110"
          y="182"
          textAnchor="middle"
          fill="var(--ink)"
          className="text-[15px] font-medium"
        >
          price not found
        </text>
      </g>
    </svg>
  );
}

async function Picks() {
  const { items } = await getDeals({ sort: "discount_desc", page_size: 4 });
  if (items.length === 0) return null;
  return (
    <section className="mx-auto max-w-[1100px] px-4 pt-12 pb-[72px] sm:px-8">
      <h2 className="m-0 font-display text-[22px] font-medium">
        People are looking at these right now
      </h2>
      <ul className="mt-[18px] mb-0 grid list-none grid-cols-[repeat(auto-fill,minmax(min(100%,230px),1fr))] gap-4 p-0">
        {items.map((m, i) => (
          <li key={m.id}>
            <Link
              href={`/deals/${m.id}`}
              className="srow grid grid-cols-[56px_minmax(0,1fr)] items-center gap-3 rounded-xl border border-line bg-white p-2.5 text-ink no-underline"
            >
              <ProductShot
                src={m.image_url}
                alt=""
                index={i}
                sizes="56px"
                className="h-14 w-14"
              />
              <span className="min-w-0">
                <span className="block truncate font-semibold">{m.name}</span>
                <span className="text-sm text-muted">
                  {formatNpr(m.discounted_price)},{" "}
                  <span className="font-semibold text-rust">
                    {formatPct(m.discount_pct)} off
                  </span>
                </span>
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}

export default function NotFound() {
  return (
    <SiteShell>
      <div className="border-b border-sand bg-cream-2">
        <div className="mx-auto flex max-w-[1100px] flex-wrap items-center gap-x-[72px] gap-y-10 px-4 pt-[72px] pb-[88px] sm:px-8">
          <div className="stage mx-auto flex-none">
            <div className="tilt [animation-duration:8s]">
              <Tag404 />
            </div>
          </div>
          <div className="min-w-0 flex-[1_1_420px]">
            <p className="m-0 text-[15px] font-medium text-rust">Error 404</p>
            <h1 className="mt-2.5 mb-0 font-display text-[clamp(40px,4.6vw,60px)]/[1.05] font-medium tracking-[-0.02em]">
              This page has left the shelf.
            </h1>
            <p className="mt-4 mb-0 max-w-[46ch] text-lg/[1.6] text-muted">
              The link may be old, or the offer may have ended and been removed.
              Search for the product and we&apos;ll show you today&apos;s
              prices.
            </p>
            <Form
              action="/deals"
              role="search"
              className="mt-6 flex max-w-[520px] gap-2 rounded-[14px] border-[1.5px] border-ink bg-white p-1.5"
            >
              <label htmlFor="nq" className="sr-only">
                Search offers
              </label>
              <input
                id="nq"
                name="q"
                type="search"
                maxLength={100}
                placeholder="What were you looking for?"
                className="h-[46px] min-w-0 flex-1 border-0 bg-transparent px-3 text-[17px] text-ink outline-none"
              />
              <button
                type="submit"
                className="btn gobtn min-h-[46px] rounded-[10px] border-0 bg-green px-5 font-display text-base font-semibold text-white"
              >
                Search
              </button>
            </Form>
            <div className="mt-[22px] flex flex-wrap gap-x-6 gap-y-2.5 font-semibold">
              <Link href="/" className={tlink}>
                Back to home
              </Link>
              <Link href="/deals" className={tlink}>
                See all deals
              </Link>
            </div>
          </div>
        </div>
      </div>
      <Suspense fallback={null}>
        <Picks />
      </Suspense>
    </SiteShell>
  );
}
