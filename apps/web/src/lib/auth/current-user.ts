import "server-only";

import { unstable_rethrow } from "next/navigation";
import { cache } from "react";

import type { Schemas } from "@/lib/api";
import { authedApi } from "@/lib/api/server";

/** How long to wait for `/auth/me` before treating the visitor as signed out. */
const ME_TIMEOUT_MS = 3000;

/** Fetch's own network failure (undici: `TypeError("fetch failed")`) or our timeout. */
function isUnreachable(error: unknown): boolean {
  if (error instanceof TypeError) return error.message === "fetch failed";
  return (
    error instanceof DOMException &&
    (error.name === "TimeoutError" || error.name === "AbortError")
  );
}

/**
 * The signed-in user, or null when signed out or the API is unreachable.
 * Deduplicated per request with React `cache`. Reads the request cookie, so it is dynamic:
 * call it behind `<Suspense>` and never inside `'use cache'`.
 */
export const getCurrentUser = cache(
  async (): Promise<Schemas["UserResponse"] | null> => {
    try {
      const client = await authedApi();
      const { data, response } = await client.GET("/auth/me", {
        signal: AbortSignal.timeout(ME_TIMEOUT_MS),
      });
      if (response.ok && data) return data;
      if (response.status !== 401) {
        console.warn(`[current-user] GET /auth/me returned ${response.status}`);
      }
      return null;
    } catch (error) {
      unstable_rethrow(error);
      if (!isUnreachable(error)) throw error;
      console.warn("[current-user] GET /auth/me failed:", error);
      return null;
    }
  },
);
