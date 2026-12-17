"use client";

import { ProductShot } from "@/components/deals/product-shot";
import { HeartIcon } from "@/components/layout/icons";
import { useSaved } from "@/components/saved/saved-provider";
import type { Schemas } from "@/lib/api";
import { formatNpr, formatPct } from "@/lib/format";

const FAN = ["-9deg", "0deg", "9deg"];
const SHIFT = ["-62%", "0%", "62%"];

/**
 * The Saved screen for a visitor who isn't signed in: today's top offers fan out as a saved
 * stack, each heart filling in, beside the one way in.
 */
export function SignedOut({ picks }: { picks: Schemas["DealResponse"][] }) {
  const { askSignIn } = useSaved();
  return (
    <section className="overflow-clip border-b border-line">
      <div className="mx-auto grid max-w-content items-center gap-x-16 gap-y-14 px-4 pt-12 pb-20 sm:px-8 lg:min-h-[640px] lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] lg:px-16">
        <div className="min-w-0">
          <h1 className="rise m-0 font-display text-display font-medium">
            Saved offers
          </h1>
          <h2 className="mt-8 mb-0 font-display text-title font-medium">
            Sign in to see your saved offers
          </h2>
          <p className="mt-3 mb-0 max-w-[40ch] leading-[1.55] text-muted">
            Save offers with the heart, and we&apos;ll show you here when their
            price changes or they&apos;re about to end.
          </p>
          <button
            type="button"
            onClick={() =>
              askSignIn("Sign in to see your saved offers", "/saved")
            }
            className="btn gobtn mt-7 inline-flex min-h-12 items-center rounded-xl border-0 bg-green px-6 font-display text-base font-semibold text-surface"
          >
            Sign in with Google
          </button>
        </div>
        {picks.length === 3 ? (
          <div
            aria-hidden="true"
            className="fan relative mx-auto h-[360px] w-full max-w-[560px] sm:h-[420px]"
          >
            {picks.map((d, i) => (
              <div
                key={d.id}
                className="absolute top-6 left-1/2 w-[min(46%,220px)] rounded-2xl border border-line bg-surface p-2 shadow-raised"
                style={
                  {
                    "--i": i,
                    zIndex: i === 1 ? 2 : 1,
                    transform: `translateX(calc(-50% + ${SHIFT[i]})) rotate(${FAN[i]}) translateY(${i === 1 ? "-12px" : "12px"})`,
                  } as React.CSSProperties
                }
              >
                <span className="relative block">
                  <ProductShot
                    src={d.image_url}
                    alt=""
                    index={i}
                    sizes="220px"
                    className="rounded-xl"
                  />
                  <span className="absolute top-2 right-2 grid h-9 w-9 place-items-center rounded-full bg-surface text-rust shadow-soft">
                    <span
                      className="heart-fill"
                      style={{ "--i": i } as React.CSSProperties}
                    >
                      <HeartIcon filled size={18} />
                    </span>
                  </span>
                </span>
                <span className="block truncate px-1.5 pt-2.5 text-sm font-medium text-ink">
                  {d.name}
                </span>
                <span className="flex items-center gap-2 px-1.5 pt-1 pb-1.5">
                  <span className="font-display text-lg font-semibold text-ink tabular-nums">
                    {formatNpr(d.discounted_price)}
                  </span>
                  <span className="rounded-md bg-rust px-1.5 py-0.5 text-sm font-semibold text-surface tabular-nums">
                    {formatPct(d.discount_pct)} off
                  </span>
                </span>
              </div>
            ))}
          </div>
        ) : null}
      </div>
    </section>
  );
}
