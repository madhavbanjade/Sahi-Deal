import Link from "next/link";
import { connection } from "next/server";

import {
  DealGrid,
  DealGridSkeleton,
  EmptyState,
} from "@/components/deals/deal-grid";
import { getDeals } from "@/lib/deals";

const COUNT = 6;
const grid = "lg:grid-cols-3 xl:grid-cols-3";

/**
 * Biggest discounts right now. `connection()` keeps the fetch out of `next build`
 * (no API there); the result is still cached for 60 s by `getDeals`.
 */
export async function TopDiscounts() {
  await connection();
  const { items } = await getDeals({ sort: "discount_desc", page_size: COUNT });
  return items.length > 0 ? (
    <DealGrid deals={items} className={grid} />
  ) : (
    <EmptyState title="No deals right now">
      Stores are checked every few hours. Offers we haven&apos;t seen recently
      are hidden, so check back soon.
    </EmptyState>
  );
}

export function TopDiscountsSkeleton() {
  return <DealGridSkeleton count={COUNT} className={grid} />;
}

export function TopDiscountsHeader() {
  return (
    <div className="flex items-center justify-between gap-4">
      <h2 id="top-discounts-title" className="text-section-sm sm:text-section">
        Top discounts
      </h2>
      <Link
        href="/deals"
        className="text-h2 text-brand underline-offset-4 hover:underline"
      >
        See all<span className="sr-only"> deals</span>
      </Link>
    </div>
  );
}
