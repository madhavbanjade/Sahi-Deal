"use client";

const rtf = new Intl.RelativeTimeFormat("en", { numeric: "auto" });

/** "5 min ago", "2 hours ago", "yesterday": from the browser's clock, so cached pages stay true. */
export function timeAgo(iso: string, now = Date.now()): string {
  const min = Math.round((now - Date.parse(iso)) / 60_000);
  if (min < 1) return "just now";
  if (min < 60) return `${min} min ago`;
  const h = Math.round(min / 60);
  if (h < 24) return rtf.format(-h, "hour");
  return rtf.format(-Math.round(h / 24), "day");
}

export function TimeAgo({ iso }: { iso: string }) {
  return <span suppressHydrationWarning>{timeAgo(iso)}</span>;
}
