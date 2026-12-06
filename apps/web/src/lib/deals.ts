import "server-only";

import { cacheLife } from "next/cache";

import { unwrap, type Schemas } from "@/lib/api";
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
};

export function parseCategory(value: unknown): CategorySlug | undefined {
  return typeof value === "string" && Object.hasOwn(CATEGORIES, value)
    ? (value as CategorySlug)
    : undefined;
}

/** Deal data may be up to 60 s old (architecture: `revalidate: 60` on deal fetches). */
export async function getDeals(query: DealQuery): Promise<Schemas["DealPage"]> {
  "use cache";
  cacheLife({ stale: 60, revalidate: 60, expire: 3600 });
  return unwrap(api.GET("/deals", { params: { query } }));
}
