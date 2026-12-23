"use client";

import { useState } from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";

import type { Schemas } from "@/lib/api";
import { DISCOUNTS, SORTS, type DealSort } from "@/lib/sorts";

const box = "h-[18px] w-[18px] m-0 accent-ink";
const row = "flex min-h-[34px] cursor-pointer items-center gap-2.5 text-[15px]";
const legend = "mb-2 font-semibold";
const priceInput =
  "h-11 w-full min-w-0 rounded-[10px] border border-line bg-surface px-3 text-[15px] text-ink";

/** Writes filter changes to the URL (from page 1); the server page reads them back. */
function useUrl() {
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();
  return {
    params,
    set(update: (p: URLSearchParams) => void) {
      const next = new URLSearchParams(params);
      update(next);
      next.delete("page");
      const qs = next.toString();
      router.replace(qs ? `${pathname}?${qs}` : pathname, { scroll: false });
    },
  };
}

/** A "Any ..." select for one URL param. Uncontrolled and keyed by the URL value, like the radios. */
function PickSelect({
  param,
  label,
  any,
  options,
}: {
  param: string;
  label: string;
  any: string;
  options: string[];
}) {
  const { params, set } = useUrl();
  const value = params.get(param) ?? "";
  // A picked value missing from the list stays an option, so the select never contradicts the URL.
  const all = value && !options.includes(value) ? [value, ...options] : options;
  if (all.length === 0) return null;
  return (
    <fieldset key={`${param}-${value}`} className="m-0 border-0 p-0">
      <legend className={legend}>{label}</legend>
      <select
        aria-label={label}
        defaultValue={value}
        onChange={(e) =>
          set((p) =>
            e.target.value ? p.set(param, e.target.value) : p.delete(param),
          )
        }
        className="h-[42px] w-full rounded-[10px] border border-line bg-surface px-3 text-[15px] font-medium text-ink"
      >
        <option value="">{any}</option>
        {all.map((o) => (
          <option key={o} value={o}>
            {o}
          </option>
        ))}
      </select>
    </fieldset>
  );
}

/** The Filters column: shops, price, discount, "ending in 3 days", brand and location. */
export function DealFilters({
  stores,
  brands,
}: {
  stores: Schemas["StoreWithCountResponse"][];
  brands: string[];
}) {
  const { params, set } = useUrl();
  const [open, setOpen] = useState(false);
  const areas = [
    ...new Set(stores.flatMap((s) => (s.area ? [s.area] : []))),
  ].sort();
  const picked = params.getAll("store");
  const disc = params.get("min_discount") ?? "";

  function toggleStore(slug: string, on: boolean) {
    set((p) => {
      // No `store` in the URL means every shop; unticking one lists the rest.
      const current = picked.length ? picked : stores.map((s) => s.slug);
      const next = on ? [...current, slug] : current.filter((s) => s !== slug);
      p.delete("store");
      if (next.length < stores.length)
        for (const s of next) p.append("store", s);
    });
  }

  function setPrice(key: "min_price" | "max_price", value: string) {
    const clean = value.replace(/[^\d]/g, "");
    if (clean === (params.get(key) ?? "")) return;
    set((p) => (clean ? p.set(key, clean) : p.delete(key)));
  }

  return (
    <aside
      aria-label="Filters"
      className="flex max-w-[260px] flex-[1_1_240px] flex-col gap-7 max-[560px]:max-w-none lg:sticky lg:top-24"
    >
      <div className="flex items-baseline justify-between border-b-[1.5px] border-ink pb-2.5">
        <h2 className="m-0 font-display text-title font-medium">Filters</h2>
        <div className="flex items-baseline gap-1">
          <button
            type="button"
            aria-expanded={open}
            aria-controls="filter-fields"
            onClick={() => setOpen(!open)}
            className="chipx min-h-8 rounded-lg border-0 bg-transparent px-2 text-sm font-medium text-muted lg:hidden"
          >
            {open ? "Hide filters" : "Show filters"}
          </button>
          <button
            type="button"
            onClick={() =>
              set((p) => {
                for (const k of [
                  "store",
                  "min_price",
                  "max_price",
                  "min_discount",
                  "ending_within_days",
                  "brand",
                  "area",
                  "new_today",
                ])
                  p.delete(k);
              })
            }
            className="chipx min-h-8 rounded-lg border-0 bg-transparent px-2 text-sm font-medium text-muted"
          >
            Clear all
          </button>
        </div>
      </div>
      <div
        id="filter-fields"
        className={`${open ? "flex" : "hidden"} flex-col gap-7 lg:flex`}
      >
        <fieldset className="m-0 border-0 p-0">
          <legend className={legend}>Shop</legend>
          {stores.map((s) => (
            <label key={s.slug} className={row}>
              <input
                type="checkbox"
                className={box}
                checked={picked.length === 0 || picked.includes(s.slug)}
                onChange={(e) => toggleStore(s.slug, e.target.checked)}
              />
              <span className="flex-1">{s.name}</span>
              <span className="text-[13px] text-muted tabular-nums">
                {s.deal_count}
              </span>
            </label>
          ))}
        </fieldset>
        <fieldset className="m-0 border-0 p-0">
          <legend className="mb-2.5 font-semibold">Price, Rs</legend>
          <form
            className="flex items-center gap-2"
            onSubmit={(e) => {
              e.preventDefault();
              const f = new FormData(e.currentTarget);
              set((p) => {
                for (const k of ["min_price", "max_price"] as const) {
                  const v = String(f.get(k) ?? "").replace(/[^\d]/g, "");
                  if (v) p.set(k, v);
                  else p.delete(k);
                }
              });
            }}
          >
            <input
              key={`min-${params.get("min_price")}`}
              name="min_price"
              aria-label="Minimum price"
              placeholder="Min"
              inputMode="numeric"
              defaultValue={params.get("min_price") ?? ""}
              onBlur={(e) => setPrice("min_price", e.target.value)}
              className={priceInput}
            />
            <span className="text-muted">to</span>
            <input
              key={`max-${params.get("max_price")}`}
              name="max_price"
              aria-label="Maximum price"
              placeholder="Max"
              inputMode="numeric"
              defaultValue={params.get("max_price") ?? ""}
              onBlur={(e) => setPrice("max_price", e.target.value)}
              className={priceInput}
            />
            <button type="submit" className="sr-only">
              Apply price
            </button>
          </form>
        </fieldset>
        {/* Uncontrolled, remounted per URL value: a click shows at once while the URL catches up. */}
        <fieldset key={`disc-${disc}`} className="m-0 border-0 p-0">
          <legend className={legend}>Discount</legend>
          {DISCOUNTS.map(([label, value]) => (
            <label key={label} className={row}>
              <input
                type="radio"
                name="disc"
                className={box}
                defaultChecked={disc === value}
                onChange={() =>
                  set((p) =>
                    value
                      ? p.set("min_discount", value)
                      : p.delete("min_discount"),
                  )
                }
              />
              {label}
            </label>
          ))}
        </fieldset>
        <fieldset
          key={`ending-${params.get("ending_within_days")}`}
          className="m-0 border-0 p-0"
        >
          <legend className={legend}>Ending</legend>
          <label className={row}>
            <input
              type="checkbox"
              className={box}
              defaultChecked={params.get("ending_within_days") === "3"}
              onChange={(e) =>
                set((p) =>
                  e.target.checked
                    ? p.set("ending_within_days", "3")
                    : p.delete("ending_within_days"),
                )
              }
            />
            In 3 days or less
          </label>
        </fieldset>
        <PickSelect
          param="brand"
          label="Brand"
          any="Any brand"
          options={brands}
        />
        <PickSelect
          param="area"
          label="Location"
          any="Any location"
          options={areas}
        />
      </div>
    </aside>
  );
}

/** "Sort by" select. */
export function SortSelect({ value }: { value: DealSort }) {
  const { set } = useUrl();
  return (
    <div className="flex items-center gap-2.5">
      <label htmlFor="dsort" className="text-[15px] text-muted">
        Sort by
      </label>
      <select
        id="dsort"
        value={value}
        onChange={(e) =>
          set((p) =>
            e.target.value === "discount_desc"
              ? p.delete("sort")
              : p.set("sort", e.target.value),
          )
        }
        className="h-[42px] rounded-[10px] border border-line bg-surface px-3 text-[15px] font-medium text-ink"
      >
        {Object.entries(SORTS).map(([v, label]) => (
          <option key={v} value={v}>
            {label}
          </option>
        ))}
      </select>
    </div>
  );
}
