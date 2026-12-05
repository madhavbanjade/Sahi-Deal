import "server-only";

import { headers } from "next/headers";
import createClient, { type Client } from "openapi-fetch";

import { SERVER_API_URL } from "./config";
import type { paths } from "./generated/schema";

/** Server client without cookies: for public reads such as `/health`. */
export const api = createClient<paths>({ baseUrl: SERVER_API_URL });

/**
 * Server client that forwards the incoming request's cookie header (the session).
 * Reads request headers, so it is dynamic: never use it inside `'use cache'`.
 */
export async function authedApi(): Promise<Client<paths>> {
  const cookie = (await headers()).get("cookie");
  return createClient<paths>({
    baseUrl: SERVER_API_URL,
    headers: cookie ? { cookie } : {},
  });
}
