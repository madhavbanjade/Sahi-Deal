"use client";

import { HeartIcon } from "@/components/layout/icons";
import { useSaved } from "@/components/saved/saved-provider";
import { cn } from "@/lib/utils";

/** The heart on an offer: saves or removes it, or asks the visitor to sign in first. */
export function SaveHeart({
  deal,
  className,
}: {
  deal: { id: number; name: string };
  className?: string;
}) {
  const { ids, toggle } = useSaved();
  const saved = ids?.has(deal.id) ?? false;
  return (
    <button
      type="button"
      aria-pressed={saved}
      aria-label={
        saved ? `Remove ${deal.name} from saved` : `Save ${deal.name}`
      }
      onClick={() => toggle(deal)}
      className={cn(
        "heartbtn grid place-items-center border-0 bg-transparent",
        saved ? "text-rust" : "text-muted",
        className,
      )}
    >
      <HeartIcon filled={saved} size={20} />
    </button>
  );
}
