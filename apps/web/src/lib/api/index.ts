import type { components } from "./generated/schema";

// Browser-and-server-safe exports only. Server code imports `api` / `authedApi` from "./server".
export { ApiError, browserApi, fieldErrors, unwrap } from "./client";

/** API schemas by name, e.g. `Schemas["HealthResponse"]`. */
export type Schemas = components["schemas"];
