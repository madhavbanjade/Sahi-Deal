"use client";

import { HeartIcon } from "@/components/layout/icons";
import { useSaved } from "@/components/saved/saved-provider";

/** The Detail page's "Save offer" button. */
export function SaveButton({ deal }: { deal: { id: number; name: string } }) {
  const { ids, toggle } = useSaved();
  const saved = ids?.has(deal.id) ?? false;
  return (
    <button
      type="button"
      aria-pressed={saved}
      onClick={() => toggle(deal)}
      className="btn savebtn2 inline-flex min-h-[54px] items-center gap-2 rounded-xl border border-ink bg-white px-5 font-display text-base font-semibold text-ink"
    >
      <span className={saved ? "text-rust" : undefined}>
        <HeartIcon filled={saved} />
      </span>
      {saved ? "Saved" : "Save offer"}
    </button>
  );
}
