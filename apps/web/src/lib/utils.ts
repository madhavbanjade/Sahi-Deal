export { cn } from "cn";

/** `/deals` with the given search params, leaving out empty ones so URLs stay clean. */
export function dealsHref(params: Record<string, string | undefined>): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value) search.set(key, value);
  }
  const qs = search.toString();
  return qs ? `/deals?${qs}` : "/deals";
}
