import "server-only";

import { cacheLife } from "next/cache";

import { ApiError, unwrap, type Schemas } from "@/lib/api";
import type { operations } from "@/lib/api/generated/schema";
import { api } from "@/lib/api/server";

export type DealQuery = NonNullable<
  operations["list_deals"]["parameters"]["query"]
>;
export type CategorySlug = NonNullable<DealQuery["category"]>;

/** Home tile copy and icon per category. Typed by the API's enum, so a new slug fails typecheck. */
export const CATEGORIES: Record<
  CategorySlug,
  { name: string; blurb: string; icon: string }
> = {
  clothing: {
    name: "Clothing",
    blurb: "Shoes, shirts and jackets on sale.",
    icon: "/home/clothing.svg",
  },
  food: {
    name: "Food",
    blurb: "Lunch, dinner and late-night offers near you.",
    icon: "/home/food.svg",
  },
  electronics: {
    name: "Electronics",
    blurb: "Compare final prices before you buy.",
    icon: "/home/electronics.svg",
  },
  beauty: {
    name: "Beauty",
    blurb: "Makeup and skincare offers.",
    icon: "/home/beauty.svg",
  },
};

export type DealSort = NonNullable<DealQuery["sort"]>;

/** Sort dropdown labels, in menu order. The first is the API default. */
export const SORTS: Record<DealSort, string> = {
  discount_desc: "Biggest discount",
  price_asc: "Price: low to high",
  price_desc: "Price: high to low",
  newest: "Newest",
};

export function parseCategory(value: unknown): CategorySlug | undefined {
  return typeof value === "string" && Object.hasOwn(CATEGORIES, value)
    ? (value as CategorySlug)
    : undefined;
}

export function parseSort(value: unknown): DealSort | undefined {
  return typeof value === "string" && Object.hasOwn(SORTS, value)
    ? (value as DealSort)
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

export async function getStores(): Promise<Schemas["StoreResponse"][]> {
  "use cache";
  cacheLife("hours");
  return unwrap(api.GET("/stores"));
}
