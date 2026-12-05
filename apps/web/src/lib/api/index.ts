import type { components } from "./generated/schema";

export { api, ApiError, unwrap } from "./client";

/** API schemas by name, e.g. `Schemas["HealthResponse"]`. */
export type Schemas = components["schemas"];
