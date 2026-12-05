// 127.0.0.1, not localhost: Node on Windows can resolve localhost to ::1 while uvicorn binds 127.0.0.1.
// Caveat for Phase 5 auth: the browser app runs on localhost:3000 but this default API host is
// 127.0.0.1:8000. Those are different sites, so a SameSite=Lax session cookie set by the API won't
// be sent on credentialed browser calls. Before then, use a shared host for both (or split this
// into separate server and browser base URLs).
export const API_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";
