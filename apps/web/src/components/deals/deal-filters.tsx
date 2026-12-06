"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";

import { Button, buttonVariants } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { cn, dealsHref } from "@/lib/utils";

type Option = { value: string; label: string };

const selectClass =
  "w-full rounded-[10px] border border-input bg-surface px-3 py-2.5 text-body outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50";
const legendClass = "mb-2 text-caption text-muted-foreground";

/** Chip/Tab and Chip/TabActive (Figma 2:150, 2:148) as radio buttons. */
const chipClass =
  "relative cursor-pointer rounded-full border border-border bg-surface px-3.5 py-2 text-caption has-checked:border-brand has-checked:bg-brand has-checked:text-brand-foreground has-focus-visible:ring-3 has-focus-visible:ring-ring/50 hover:not-has-checked:bg-muted";

type DealFiltersProps = {
  /** The current search params (without `page`). */
  params: Record<string, string>;
  categories: Option[];
  stores: Option[];
  discounts: Option[];
};

/**
 * Filter sidebar. Submitting navigates to `/deals` with the non-empty fields, keeping
 * the search and sort; without JS it is a plain GET form.
 */
export function DealFilters({
  params,
  categories,
  stores,
  discounts,
}: DealFiltersProps) {
  const router = useRouter();

  function onSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const next: Record<string, string> = {};
    for (const [key, value] of new FormData(event.currentTarget)) {
      if (typeof value === "string") next[key] = value.trim();
    }
    router.push(dealsHref(next));
  }

  return (
    <form
      // Remount on navigation so the uncontrolled fields show the new URL's values.
      key={JSON.stringify(params)}
      action="/deals"
      onSubmit={onSubmit}
      aria-label="Filters"
      className="flex flex-col gap-5 rounded-xl border border-border bg-surface p-4"
    >
      <input type="hidden" name="q" defaultValue={params.q ?? ""} />
      <input type="hidden" name="sort" defaultValue={params.sort ?? ""} />

      <fieldset>
        <legend className={legendClass}>Category</legend>
        <div className="flex flex-wrap gap-2">
          {[{ value: "", label: "All" }, ...categories].map((option) => (
            <label key={option.value} className={chipClass}>
              <input
                type="radio"
                name="category"
                value={option.value}
                defaultChecked={(params.category ?? "") === option.value}
                className="absolute inset-0 cursor-pointer appearance-none rounded-full opacity-0"
              />
              {option.label}
            </label>
          ))}
        </div>
      </fieldset>

      <label className="flex flex-col">
        <span className={legendClass}>Store</span>
        <select
          name="store"
          defaultValue={params.store ?? ""}
          className={selectClass}
        >
          <option value="">All stores</option>
          {stores.map((store) => (
            <option key={store.value} value={store.value}>
              {store.label}
            </option>
          ))}
        </select>
      </label>

      <fieldset>
        <legend className={legendClass}>Price (Rs)</legend>
        <div className="flex items-center gap-2">
          <Input
            type="number"
            name="min_price"
            min={0}
            step="any"
            inputMode="decimal"
            placeholder="Min"
            aria-label="Minimum price"
            defaultValue={params.min_price ?? ""}
            className="py-2.5"
          />
          <span aria-hidden="true" className="text-muted-foreground">
            –
          </span>
          <Input
            type="number"
            name="max_price"
            min={0}
            step="any"
            inputMode="decimal"
            placeholder="Max"
            aria-label="Maximum price"
            defaultValue={params.max_price ?? ""}
            className="py-2.5"
          />
        </div>
      </fieldset>

      <label className="flex flex-col">
        <span className={legendClass}>Minimum discount</span>
        <select
          name="min_discount"
          defaultValue={params.min_discount ?? ""}
          className={selectClass}
        >
          <option value="">Any discount</option>
          {discounts.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      </label>

      <div className="flex flex-col gap-2">
        <Button type="submit" size="lg">
          Apply filters
        </Button>
        <Link
          href={dealsHref({ q: params.q, sort: params.sort })}
          className={cn(buttonVariants({ variant: "ghost", size: "lg" }))}
        >
          Clear filters
        </Link>
      </div>
    </form>
  );
}

/** Sort dropdown: applies on change and goes back to page 1. */
export function SortSelect({
  params,
  options,
}: {
  params: Record<string, string>;
  /** The first option is the API default, left out of the URL. */
  options: Option[];
}) {
  const router = useRouter();
  const defaultSort = options[0]?.value;

  return (
    <label className="flex items-center gap-2 text-body">
      <span className="whitespace-nowrap text-muted-foreground">Sort by</span>
      <select
        value={params.sort ?? defaultSort}
        onChange={(event) => {
          const sort = event.target.value;
          router.push(
            dealsHref({
              ...params,
              sort: sort === defaultSort ? undefined : sort,
            }),
          );
        }}
        className={cn(selectClass, "w-auto")}
      >
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </label>
  );
}
