import createClient from "openapi-fetch";

import { API_URL } from "./config";
import type { paths } from "./generated/schema";

export const api = createClient<paths>({ baseUrl: API_URL });

/** A non-2xx response from the API. `detail` is FastAPI's `{detail}` message when the body has one. */
export class ApiError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(`API ${status}: ${detail}`);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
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

/**
 * Resolves to the response data, or throws `ApiError` on a non-2xx response.
 * Network failures (API down, DNS, CORS) reject from fetch itself and propagate unchanged.
 */
export async function unwrap<T>(
  p: Promise<{ data?: T; error?: unknown; response: Response }>,
): Promise<T> {
  const { data, error, response } = await p;
  if (!response.ok) {
    throw new ApiError(response.status, detailFrom(error, response));
  }
  // A 2xx with no body (204) leaves data undefined; callers type such endpoints accordingly.
  return data as T;
}
