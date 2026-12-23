import "server-only";

import { cacheLife } from "next/cache";

import { ApiError, unwrap, type Schemas } from "@/lib/api";
import type { operations } from "@/lib/api/generated/schema";
import { api } from "@/lib/api/server";

export { DISCOUNTS, parseSort, SORTS, type DealSort } from "@/lib/sorts";

export type DealQuery = NonNullable<
  operations["list_deals"]["parameters"]["query"]
>;
export type CategorySlug = NonNullable<DealQuery["category"]>;

/** Explorer copy per category. Typed by the API's enum, so a new slug fails typecheck. */
export const CATEGORIES: Record<CategorySlug, { name: string; blurb: string }> =
  {
    clothing: {
      name: "Clothing",
      blurb: "Jackets, kurtas, shoes, winter wear",
    },
    food: {
      name: "Food",
      blurb: "Groceries, snacks, drinks, household",
    },
    electronics: {
      name: "Electronics",
      blurb: "Speakers, earbuds, TVs, laptops",
    },
    beauty: {
      name: "Beauty & Cosmetics",
      blurb: "Skincare, makeup, haircare",
    },
  };

export function parseCategory(value: unknown): CategorySlug | undefined {
  return typeof value === "string" && Object.hasOwn(CATEGORIES, value)
    ? (value as CategorySlug)
    : undefined;
}

const dealCache = { stale: 60, revalidate: 60, expire: 3600 };

/** Deal data may be up to 60 s old (architecture: `revalidate: 60` on deal fetches). */
export async function getDeals(query: DealQuery): Promise<Schemas["DealPage"]> {
  "use cache";
  cacheLife(dealCache);
  return unwrap(api.GET("/deals", { params: { query } }));
}

/** One deal, or `null` when the API says 404 (missing or no longer a deal). */
export async function getDeal(
  id: number,
): Promise<Schemas["DealResponse"] | null> {
  "use cache";
  cacheLife(dealCache);
  try {
    return await unwrap(
      api.GET("/deals/{deal_id}", { params: { path: { deal_id: id } } }),
    );
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) return null;
    throw error;
  }
}

/** Active shops with how many deals each has now. */
export async function getStores(): Promise<
  Schemas["StoreWithCountResponse"][]
> {
  "use cache";
  cacheLife("hours");
  return unwrap(api.GET("/stores"));
}

export async function getCategories(): Promise<Schemas["CategoryResponse"][]> {
  "use cache";
  cacheLife("hours");
  return unwrap(api.GET("/categories"));
}

/** Top-level categories with counts and their subcategories (small ones are already dropped by the API). */
export async function getCategoryTree(): Promise<Schemas["CategoryNode"][]> {
  "use cache";
  cacheLife("hours");
  return unwrap(api.GET("/categories/tree"));
}

/** Brands of current offers in a category or subcategory; empty until brands are filled in. */
export async function getBrands(category?: string): Promise<string[]> {
  "use cache";
  cacheLife(dealCache);
  return unwrap(api.GET("/brands", { params: { query: { category } } }));
}

/** Sales running now, soonest-ending first. The header's hot link is the first one. */
export async function getSaleEvents(): Promise<Schemas["SaleEventResponse"][]> {
  "use cache";
  cacheLife(dealCache);
  return unwrap(api.GET("/sale-events"));
}

/** Per category: deal count, shop count and average discount. */
export async function getCategoryStats(): Promise<
  Schemas["CategoryStatsResponse"][]
> {
  "use cache";
  cacheLife(dealCache);
  return unwrap(api.GET("/categories/stats"));
}

/** The week's most searched terms; empty when nobody searched yet. */
export async function getPopularSearches(limit: number): Promise<string[]> {
  "use cache";
  cacheLife(dealCache);
  return unwrap(api.GET("/searches/popular", { params: { query: { limit } } }));
}

/** One product across shops, cheapest first; null when nothing matches. */
export async function getCompare(
  query: { product_id: number } | { q: string },
): Promise<Schemas["CompareResponse"] | null> {
  "use cache";
  cacheLife(dealCache);
  try {
    return await unwrap(api.GET("/compare", { params: { query } }));
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) return null;
    throw error;
  }
}

/** The first of `deals` that more than one shop sells, else the first that matched at all. */
export async function pickCompare(
  deals: Schemas["DealResponse"][],
): Promise<Schemas["CompareResponse"] | null> {
  // A "comparison" of one shop compares nothing: show the block only once a product is in two.
  for (const d of deals) {
    const c = await getCompare({ product_id: d.id });
    if (c && c.offers.length > 1) return c;
  }
  return null;
}

/** The daily lowest price over the last 30 days. */
export async function getPriceHistory(
  id: number,
): Promise<Schemas["PricePoint"][]> {
  "use cache";
  cacheLife(dealCache);
  return unwrap(
    api.GET("/compare/{deal_id}/history", {
      params: { path: { deal_id: id } },
    }),
  );
}

export async function getSimilar(
  id: number,
): Promise<Schemas["DealResponse"][]> {
  "use cache";
  cacheLife(dealCache);
  return unwrap(
    api.GET("/deals/{deal_id}/similar", { params: { path: { deal_id: id } } }),
  );
}
