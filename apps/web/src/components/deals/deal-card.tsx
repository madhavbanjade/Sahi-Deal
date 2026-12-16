import Link from "next/link";

import { EndsChip } from "@/components/deals/ends-chip";
import { ProductShot } from "@/components/deals/product-shot";
import { TimeAgo } from "@/components/deals/time-ago";
import { SaveHeart } from "@/components/saved/save-heart";
import type { Schemas } from "@/lib/api";
import { formatNpr, formatPct } from "@/lib/format";

/** The Deals grid card: photo with discount (and days-left) chips, shop, name, prices and a heart. */
export function DealCard({
  deal,
  index,
}: {
  deal: Schemas["DealResponse"];
  index: number;
}) {
  return (
    <li className="dcard relative flex flex-col overflow-hidden rounded-[14px] border border-line bg-white">
      <span className="relative">
        <ProductShot
          src={deal.image_url}
          alt=""
          index={index}
          sizes="(min-width: 1200px) 280px, (min-width: 640px) 45vw, 90vw"
          className="aspect-[4/3] rounded-none"
        />
        <span className="absolute top-3 left-3 rounded-full bg-mustard px-2.5 py-1 font-display text-sm font-semibold text-mustard-ink">
          {formatPct(deal.discount_pct)} off
        </span>
        {/* Scraped offers rarely say when they end; a chip on every card saying so is noise. */}
        {deal.ends_at ? (
          <EndsChip endsAt={deal.ends_at} className="absolute top-3 right-3" />
        ) : null}
      </span>
      <span className="flex flex-1 flex-col gap-1 px-4 pt-3.5 pb-4">
        <span className="text-[13px] text-muted">
          {deal.store.name}, checked <TimeAgo iso={deal.last_seen_at} />
        </span>
        <Link
          href={`/deals/${deal.id}`}
          className="dname line-clamp-2 pr-10 text-base/[1.35] font-semibold text-ink no-underline after:absolute after:inset-0"
        >
          {deal.name}
        </Link>
        <span className="mt-auto flex items-baseline gap-2 pt-2 pr-10">
          <span className="font-display text-[22px] font-semibold tabular-nums">
            {formatNpr(deal.discounted_price)}
          </span>
          <s className="text-sm text-muted">{formatNpr(deal.original_price)}</s>
        </span>
      </span>
      <SaveHeart
        deal={deal}
        className="absolute right-2.5 bottom-3.5 z-10 h-10 w-10 rounded-full"
      />
    </li>
  );
}
