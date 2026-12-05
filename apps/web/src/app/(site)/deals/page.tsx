import type { Metadata } from "next";

import { DealGrid, EmptyState } from "@/components/deals/deal-grid";
import { Pagination } from "@/components/deals/pagination";
import { Container } from "@/components/layout/container";
import { CATEGORIES, getDeals, parseCategory } from "@/lib/deals";

export const metadata: Metadata = { title: "Deals" };

const PAGE_SIZE = 24;

function first(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

export default async function DealsPage({ searchParams }: PageProps<"/deals">) {
  const raw = await searchParams;
  // Clamped to the API limits (q max 100 chars, page max 1000) so a long URL gets an empty state, not a 422.
  const q = first(raw.q)?.trim().slice(0, 100) || undefined;
  const category = parseCategory(first(raw.category));
  const requested = Number.parseInt(first(raw.page) ?? "", 10);
  const page =
    Number.isInteger(requested) && requested > 1
      ? Math.min(requested, 1000)
      : 1;

  const result = await getDeals({ q, category, page, page_size: PAGE_SIZE });
  const totalPages = Math.ceil(result.total / PAGE_SIZE);

  // Only the params this page understands, so pagination links stay clean.
  const kept: Record<string, string> = {};
  if (q) kept.q = q;
  if (category) kept.category = category;

  const heading = q
    ? `Deals for “${q}”`
    : category
      ? `${CATEGORIES[category].name} deals`
      : "All deals";

  return (
    <Container className="flex flex-col gap-8 py-12">
      <div className="flex flex-col gap-1">
        <h1 className="text-section-sm sm:text-section">{heading}</h1>
        {result.total > 0 ? (
          <p className="text-body text-muted-foreground">
            {result.total === 1 ? "1 offer" : `${result.total} offers`}, biggest
            discount first
          </p>
        ) : null}
      </div>

      {result.items.length > 0 ? (
        <>
          <DealGrid deals={result.items} />
          <Pagination page={page} totalPages={totalPages} params={kept} />
        </>
      ) : result.total > 0 ? (
        <EmptyState
          title="No more deals"
          action={{ href: "/deals", label: "Back to the first page" }}
        >
          This page is past the last one.
        </EmptyState>
      ) : q || category ? (
        <EmptyState
          title="No deals found"
          action={{ href: "/deals", label: "See all deals" }}
        >
          Nothing on discount matches this right now. Try a shorter search or
          another category.
        </EmptyState>
      ) : (
        <EmptyState title="No deals right now">
          Stores are checked every few hours. Offers we haven&apos;t seen
          recently are hidden, so check back soon.
        </EmptyState>
      )}
    </Container>
  );
}
