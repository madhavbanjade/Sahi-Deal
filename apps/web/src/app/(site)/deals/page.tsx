import type { Metadata } from "next";

import { DealFilters, SortSelect } from "@/components/deals/deal-filters";
import { DealGrid, EmptyState } from "@/components/deals/deal-grid";
import { Pagination } from "@/components/deals/pagination";
import { Container } from "@/components/layout/container";
import { dealsHref } from "@/lib/utils";
import {
  CATEGORIES,
  getDeals,
  getStores,
  parseCategory,
  parseSort,
  SORTS,
  type CategorySlug,
  type DealSort,
} from "@/lib/deals";

export const metadata: Metadata = { title: "Deals" };

const PAGE_SIZE = 24;
const DISCOUNTS = ["10", "20", "30", "50"];

function first(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

/** A price the API accepts (0 or more, 2 decimals, under 10 digits before the point), or nothing. */
function parsePrice(value: string | undefined): string | undefined {
  if (!value || !/^\d+(\.\d+)?$/.test(value.trim())) return undefined;
  const n = Math.round(Number(value) * 100) / 100;
  return n < 1e10 ? String(n) : undefined;
}

export default async function DealsPage({ searchParams }: PageProps<"/deals">) {
  const raw = await searchParams;
  // Clamped to the API limits (q 100 chars, store 80, page 1000) so a long URL gets an empty state, not a 422.
  const q = first(raw.q)?.trim().slice(0, 100) || undefined;
  const category = parseCategory(first(raw.category));
  const store = first(raw.store)?.trim().slice(0, 80) || undefined;
  const minPrice = parsePrice(first(raw.min_price));
  const maxPrice = parsePrice(first(raw.max_price));
  const minDiscount = DISCOUNTS.find((d) => d === first(raw.min_discount));
  const sort = parseSort(first(raw.sort));
  const requested = Number.parseInt(first(raw.page) ?? "", 10);
  const page =
    Number.isInteger(requested) && requested > 1
      ? Math.min(requested, 1000)
      : 1;

  const [result, stores] = await Promise.all([
    getDeals({
      q,
      category,
      store,
      min_price: minPrice,
      max_price: maxPrice,
      min_discount: minDiscount,
      sort,
      page,
      page_size: PAGE_SIZE,
    }),
    getStores(),
  ]);
  const totalPages = Math.ceil(result.total / PAGE_SIZE);

  // Only the params this page understands, so links and forms stay clean.
  const kept: Record<string, string> = {};
  if (q) kept.q = q;
  if (category) kept.category = category;
  if (store) kept.store = store;
  if (minPrice) kept.min_price = minPrice;
  if (maxPrice) kept.max_price = maxPrice;
  if (minDiscount) kept.min_discount = minDiscount;
  if (sort && sort !== "discount_desc") kept.sort = sort;
  const filtered = Object.keys(kept).some((key) => key !== "sort");

  const heading = q
    ? `Deals for “${q}”`
    : category
      ? `${CATEGORIES[category].name} deals`
      : "All deals";

  return (
    <Container className="flex flex-col gap-8 py-12">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="flex flex-col gap-1">
          <h1 className="text-section-sm sm:text-section">{heading}</h1>
          {result.total > 0 ? (
            <p className="text-body text-muted-foreground">
              {result.total === 1 ? "1 offer" : `${result.total} offers`}
            </p>
          ) : null}
        </div>
        <SortSelect
          params={kept}
          options={(Object.keys(SORTS) as DealSort[]).map((value) => ({
            value,
            label: SORTS[value],
          }))}
        />
      </div>

      <div className="grid items-start gap-8 lg:grid-cols-[16rem_minmax(0,1fr)]">
        <aside aria-label="Filter deals">
          <DealFilters
            params={kept}
            categories={(Object.keys(CATEGORIES) as CategorySlug[]).map(
              (value) => ({ value, label: CATEGORIES[value].name }),
            )}
            stores={stores.map((s) => ({ value: s.slug, label: s.name }))}
            discounts={DISCOUNTS.map((value) => ({
              value,
              label: `${value}% or more`,
            }))}
          />
        </aside>

        <div className="flex flex-col gap-8">
          {result.items.length > 0 ? (
            <>
              <DealGrid
                deals={result.items}
                className="lg:grid-cols-2 xl:grid-cols-3"
              />
              <Pagination page={page} totalPages={totalPages} params={kept} />
            </>
          ) : result.total > 0 ? (
            <EmptyState
              title="No more deals"
              action={{
                href: dealsHref(kept),
                label: "Back to the first page",
              }}
            >
              This page is past the last one.
            </EmptyState>
          ) : filtered ? (
            <EmptyState
              title="No deals found"
              action={{ href: "/deals", label: "See all deals" }}
            >
              Nothing on discount matches this right now. Try a shorter search
              or fewer filters.
            </EmptyState>
          ) : (
            <EmptyState title="No deals right now">
              Stores are checked every few hours. Offers we haven&apos;t seen
              recently are hidden, so check back soon.
            </EmptyState>
          )}
        </div>
      </div>
    </Container>
  );
}
