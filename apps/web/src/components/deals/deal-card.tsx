import Link from "next/link";

import { EndsChip } from "@/components/deals/ends-chip";
import { ProductShot } from "@/components/deals/product-shot";
import { TimeAgo } from "@/components/deals/time-ago";
import { SaveHeart } from "@/components/saved/save-heart";
import type { Schemas } from "@/lib/api";
import { formatNpr, formatPct } from "@/lib/format";

type Deal = Schemas["DealResponse"];

/** "Rs 5,130" saved, or null when the offer saves nothing. */
export function saving(
  deal: Pick<Deal, "original_price" | "discounted_price">,
) {
  const s = Number(deal.original_price) - Number(deal.discounted_price);
  return s > 0 ? formatNpr(Math.round(s)) : null;
}

/** The shop's own star rating, when it gives one. */
export function Rating({ deal }: { deal: Deal }) {
  if (deal.rating_avg === null || deal.review_count === 0) return null;
  return (
    <span className="inline-flex items-center gap-1 text-sm text-muted">
      <svg
        width="14"
        height="14"
        viewBox="0 0 24 24"
        aria-hidden="true"
        className="text-mustard-deep"
      >
        <path
          d="M12 3l2.7 5.6 6.1.8-4.5 4.2 1.1 6.1L12 16.8 6.6 19.7l1.1-6.1L3.2 9.4l6.1-.8z"
          fill="currentColor"
        />
      </svg>
      <span className="font-semibold text-ink tabular-nums">
        {Number(deal.rating_avg).toFixed(1)}
      </span>
      <span className="tabular-nums">({deal.review_count})</span>
      <span className="sr-only">reviews on the shop</span>
    </span>
  );
}

/**
 * The offer card used on every grid: the photo with the heart and (only when known) the days
 * left; then the shop, the name, and the price block with the discount right beside the price and
 * what you save beneath it.
 */
export function DealCard({ deal, index }: { deal: Deal; index: number }) {
  const save = saving(deal);
  return (
    <li
      className="card reveal relative flex min-w-0 flex-col rounded-2xl border border-line bg-surface p-2"
      style={{ "--i": index } as React.CSSProperties}
    >
      <span className="relative block">
        <ProductShot
          src={deal.image_url}
          alt=""
          index={index}
          sizes="(min-width: 1200px) 300px, (min-width: 640px) 45vw, 90vw"
          className="aspect-square rounded-xl"
        />
        {/* Scraped offers rarely say when they end; a chip on every card saying so is noise. */}
        {deal.ends_at ? (
          <EndsChip
            endsAt={deal.ends_at}
            className="absolute bottom-2.5 left-2.5"
          />
        ) : null}
      </span>
      <span className="flex flex-1 flex-col gap-1 px-2 pt-3 pb-2">
        <span className="truncate text-sm text-muted">
          <b className="font-semibold text-ink">{deal.store.name}</b>, checked{" "}
          <TimeAgo iso={deal.last_seen_at} />
        </span>
        <Link
          href={`/deals/${deal.id}`}
          className="ulink line-clamp-2 text-base/[1.35] font-medium text-ink no-underline after:absolute after:inset-0 after:rounded-2xl"
        >
          {deal.name}
        </Link>
        <Rating deal={deal} />
        <span className="mt-auto flex flex-wrap items-center gap-x-2 gap-y-1 pt-2.5">
          <span className="font-display text-2xl/none font-semibold tracking-[-0.02em] tabular-nums">
            {formatNpr(deal.discounted_price)}
          </span>
          <span className="rounded-md bg-rust px-1.5 py-0.5 text-sm font-semibold text-surface tabular-nums">
            {formatPct(deal.discount_pct)} off
          </span>
        </span>
        <span className="flex flex-wrap gap-x-2 text-sm">
          <s className="text-muted tabular-nums">
            {formatNpr(deal.original_price)}
          </s>
          {save ? (
            <span className="font-medium text-green-hi tabular-nums">
              You save {save}
            </span>
          ) : null}
        </span>
      </span>
      <SaveHeart
        deal={deal}
        className="absolute top-3.5 right-3.5 z-10 h-10 w-10 rounded-full bg-surface shadow-soft"
      />
    </li>
  );
}
