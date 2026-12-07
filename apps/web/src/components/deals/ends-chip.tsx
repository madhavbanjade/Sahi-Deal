"use client";

import { cn } from "@/lib/utils";

const DAY = 86_400_000;
// Kathmandu is UTC+5:45 all year (no daylight saving).
const KATHMANDU = (5 * 60 + 45) * 60_000;

/** Whole Kathmandu calendar days from today to `endsAt`: 0 is today, negative has ended. */
export function daysLeft(endsAt: string, now = Date.now()): number {
  const day = (t: number) => Math.floor((t + KATHMANDU) / DAY);
  const end = Date.parse(endsAt);
  return end <= now ? -1 : day(end) - day(now);
}

export function endsLabel(days: number): string {
  if (days < 0) return "Ended";
  if (days === 0) return "Ends today";
  return days === 1 ? "1 day left" : `${days} days left`;
}

/**
 * "2 days left" chip: red at a day or less, mustard up to 3, mint after; "No end date" when the
 * shop gives none. Computed in the browser so cached pages never show a stale count.
 */
export function EndsChip({
  endsAt,
  size = "sm",
  className,
}: {
  endsAt: string | null;
  /** sm: 12px (cards, tables); md: 13px (Home). */
  size?: "sm" | "md";
  className?: string;
}) {
  const days = endsAt === null ? null : daysLeft(endsAt);
  const tone =
    days === null || days < 0
      ? "bg-stone text-muted"
      : days <= 1
        ? "bg-red-soft text-red"
        : days <= 3
          ? "bg-mustard-soft text-mustard-deep"
          : "bg-mint text-green-hi";
  return (
    <span
      suppressHydrationWarning
      className={cn(
        "inline-flex items-center rounded-full px-2.5 font-semibold whitespace-nowrap",
        size === "md" ? "py-[5px] text-[13px]" : "py-1 text-xs",
        tone,
        className,
      )}
    >
      {days === null ? "No end date" : endsLabel(days)}
    </span>
  );
}
