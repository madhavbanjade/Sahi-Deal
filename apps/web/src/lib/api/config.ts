// The browser calls the API directly with `credentials: "include"`, so the session cookie
// (SameSite=Lax, no Domain) is only sent if the API host is the same site as the web app.
// `localhost` and `127.0.0.1` are different hosts: open the app on `localhost` and keep
// NEXT_PUBLIC_API_URL on `localhost` too. Ports may differ (cookies ignore ports).
export const BROWSER_API_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

// Server-side calls use 127.0.0.1, not localhost: Node on Windows can resolve localhost to ::1
// while uvicorn binds 127.0.0.1. Server code forwards the cookie header by hand, so the host
// does not matter for auth here.
export const SERVER_API_URL =
  process.env.API_SERVER_URL ?? "http://127.0.0.1:8000";
