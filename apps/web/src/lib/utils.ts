export { cn } from "cn";

/** `/deals` with the given search params, leaving out empty ones so URLs stay clean. */
export function dealsHref(
  params: Record<string, string | string[] | undefined>,
): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    for (const one of Array.isArray(value) ? value : [value]) {
      if (one) search.append(key, one);
    }
  }
  const qs = search.toString();
  return qs ? `/deals?${qs}` : "/deals";
}
