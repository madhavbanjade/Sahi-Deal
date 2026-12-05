import { unstable_rethrow } from "next/navigation";

import { ApiError, unwrap } from "@/lib/api";
import { api } from "@/lib/api/server";
import { cn } from "@/lib/utils";

/** How long to wait for `/health` before reporting the API as unreachable. */
const HEALTH_TIMEOUT_MS = 3000;

type Health = "ok" | "unreachable";

/** Socket/DNS error codes undici puts on `TypeError.cause` when it cannot reach the host. */
const NETWORK_ERROR_CODES = new Set([
  "ECONNREFUSED",
  "ECONNRESET",
  "ENOTFOUND",
  "EAI_AGAIN",
  "ETIMEDOUT",
  "EHOSTUNREACH",
  "ENETUNREACH",
  "UND_ERR_CONNECT_TIMEOUT",
  "UND_ERR_SOCKET",
]);

/**
 * True only for fetch's own network failure. Undici rejects with `TypeError("fetch failed")`
 * and puts the real error in `.cause`. Other TypeErrors (`Invalid URL` from a bad
 * `NEXT_PUBLIC_API_URL`, programming bugs) are not outages and must reach error.tsx.
 */
function isNetworkFailure(error: TypeError): boolean {
  if (error.message === "fetch failed") return true;
  const cause: unknown = error.cause;
  return (
    typeof cause === "object" &&
    cause !== null &&
    "code" in cause &&
    typeof cause.code === "string" &&
    NETWORK_ERROR_CODES.has(cause.code)
  );
}

/** True for the errors a down, slow or failing API produces; anything else is a bug and is rethrown. */
function isApiFailure(error: unknown): boolean {
  if (error instanceof ApiError) return true;
  if (error instanceof TypeError) return isNetworkFailure(error);
  // AbortSignal.timeout rejects with a DOMException named TimeoutError.
  return (
    error instanceof DOMException &&
    (error.name === "TimeoutError" || error.name === "AbortError")
  );
}

async function checkHealth(): Promise<Health> {
  try {
    const body = await unwrap(
      api.GET("/health", { signal: AbortSignal.timeout(HEALTH_TIMEOUT_MS) }),
    );
    return body.status === "ok" ? "ok" : "unreachable";
  } catch (error) {
    unstable_rethrow(error);
    if (!isApiFailure(error)) throw error;
    console.warn("[api-status] GET /health failed:", error);
    return "unreachable";
  }
}

const pillClass =
  "inline-flex items-center gap-2 rounded-full border border-border bg-surface px-3 py-1 text-caption";

/**
 * Live API health pill. Uncached on purpose: render it inside `<Suspense>` so it streams
 * at request time and `next build` never needs a running API.
 */
export async function ApiStatus() {
  const health = await checkHealth();

  if (health === "ok") {
    return (
      <p role="status" className={pillClass}>
        <span aria-hidden="true" className="size-2 rounded-full bg-brand" />
        <span>
          API: <span className="text-brand">ok</span>
        </span>
      </p>
    );
  }

  return (
    <div className="flex flex-col items-start gap-1">
      <p role="status" className={cn(pillClass, "text-muted-foreground")}>
        <span
          aria-hidden="true"
          className="size-2 rounded-full border border-muted-foreground"
        />
        <span>
          API: <span className="text-destructive">unreachable</span>
        </span>
      </p>
      {process.env.NODE_ENV === "development" ? (
        <p className="text-caption text-muted-foreground">
          Start it with <code>npm run dev:api</code>.
        </p>
      ) : null}
    </div>
  );
}

/** Suspense fallback with the same footprint as `ApiStatus`. */
export function ApiStatusSkeleton() {
  return (
    <p
      role="status"
      className={cn(
        pillClass,
        "motion-safe:animate-pulse text-muted-foreground",
      )}
    >
      <span aria-hidden="true" className="size-2 rounded-full bg-muted" />
      <span>Checking API…</span>
    </p>
  );
}
