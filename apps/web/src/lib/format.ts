const npr = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 2 });

/** "Rs 3,499" (Indian digit grouping, as Nepal writes prices). */
export function formatNpr(amount: string | number): string {
  return `Rs ${npr.format(Number(amount))}`;
}

/** "1,284" */
export function formatCount(n: number): string {
  return npr.format(n);
}

/** A discount as a whole percent: "42%". */
export function formatPct(pct: string | number): string {
  return `${Math.round(Number(pct))}%`;
}

export function sourceHost(url: string): string {
  return new URL(url).hostname.replace(/^www\./, "");
}
