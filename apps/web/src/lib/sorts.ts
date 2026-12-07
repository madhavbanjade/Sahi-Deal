import type { operations } from "@/lib/api/generated/schema";

export type DealSort = NonNullable<
  NonNullable<operations["list_deals"]["parameters"]["query"]>["sort"]
>;

/** The "Sort by" menu, in the board's order. The first is the API default. */
export const SORTS: Partial<Record<DealSort, string>> = {
  discount_desc: "Biggest discount",
  price_asc: "Lowest price",
  ending_soon: "Ending soon",
  newest: "Newest",
};

/** The Discount radio options: label and the API's `min_discount`. */
export const DISCOUNTS = [
  ["Any discount", ""],
  ["10% or more", "10"],
  ["25% or more", "25"],
  ["40% or more", "40"],
] as const;

export function parseSort(value: unknown): DealSort | undefined {
  return typeof value === "string" && Object.hasOwn(SORTS, value)
    ? (value as DealSort)
    : undefined;
}
