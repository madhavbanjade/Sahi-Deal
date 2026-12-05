import createClient from "openapi-fetch";

import { BROWSER_API_URL } from "./config";
import type { components, paths } from "./generated/schema";

/** Browser client: sends the session cookie. Use from client components (mutations). */
export const browserApi = createClient<paths>({
  baseUrl: BROWSER_API_URL,
  credentials: "include",
});

/** A non-2xx response from the API. `detail` is FastAPI's `{detail}` message when the body has one. */
export class ApiError extends Error {
  status: number;
  detail: string;
  /** Per-field issues of a 422 response; empty otherwise. */
  issues: components["schemas"]["ValidationError"][];

  constructor(
    status: number,
    detail: string,
    issues: components["schemas"]["ValidationError"][] = [],
  ) {
    super(`API ${status}: ${detail}`);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
    this.issues = issues;
  }
}

function detailFrom(error: unknown, response: Response): string {
  if (typeof error === "object" && error !== null && "detail" in error) {
    const { detail } = error;
    // FastAPI uses a string for HTTPException and a list of issues for validation errors (422).
    return typeof detail === "string" ? detail : JSON.stringify(detail);
  }
  if (typeof error === "string" && error.length > 0) return error;
  return response.statusText || `Request failed with status ${response.status}`;
}

function issuesFrom(
  error: unknown,
): components["schemas"]["ValidationError"][] {
  if (typeof error !== "object" || error === null || !("detail" in error)) {
    return [];
  }
  const { detail } = error;
  return Array.isArray(detail)
    ? (detail as components["schemas"]["ValidationError"][])
    : [];
}

/**
 * Resolves to the response data, or throws `ApiError` on a non-2xx response.
 * Network failures (API down, DNS, CORS) reject from fetch itself and propagate unchanged.
 */
export async function unwrap<T>(
  p: Promise<{ data?: T; error?: unknown; response: Response }>,
): Promise<T> {
  const { data, error, response } = await p;
  if (!response.ok) {
    throw new ApiError(
      response.status,
      detailFrom(error, response),
      issuesFrom(error),
    );
  }
  // A 2xx with no body (204) leaves data undefined; callers type such endpoints accordingly.
  return data as T;
}

/** Maps a 422's issues to `{ fieldName: message }` using `loc[1]` (`loc[0]` is "body"). */
export function fieldErrors(err: ApiError): Record<string, string> {
  const out: Record<string, string> = {};
  for (const issue of err.issues) {
    const field = issue.loc[1];
    if (field !== undefined && !(String(field) in out)) {
      out[String(field)] = issue.msg;
    }
  }
  return out;
}
