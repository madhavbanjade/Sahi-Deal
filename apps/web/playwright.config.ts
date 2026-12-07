import { existsSync } from "node:fs";
import path from "node:path";

import { defineConfig, devices } from "@playwright/test";

// The e2e API runs against the test DB. Port comes from the root .env (POSTGRES_PORT) when
// E2E_DATABASE_URL is not set.
const rootEnv = path.resolve(__dirname, "../../.env");
if (!process.env.E2E_DATABASE_URL && existsSync(rootEnv)) {
  process.loadEnvFile(rootEnv);
}
const dbPort = process.env.POSTGRES_PORT ?? "5432";
const databaseUrl =
  process.env.E2E_DATABASE_URL ??
  `postgresql+asyncpg://sahi:sahi@localhost:${dbPort}/sahi_deal_test`;

// Ports differ from dev (3000/8000) so e2e can run next to `npm run dev`.
const WEB_PORT = 3100;
const API_PORT = 8100;
const apiOrigin = `http://127.0.0.1:${API_PORT}`;

export default defineConfig({
  testDir: "e2e",
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  reporter: process.env.CI ? [["list"], ["html", { open: "never" }]] : "list",
  use: {
    baseURL: `http://localhost:${WEB_PORT}`,
    trace: "on-first-retry",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: [
    {
      // e2e_seed refuses any database not named *_test.
      command: `uv run --directory ../api python -m alembic upgrade head && uv run --directory ../api python -m sahi_deal.db.e2e_seed && uv run --directory ../api python -m uvicorn sahi_deal.main:app --host 127.0.0.1 --port ${API_PORT}`,
      url: `${apiOrigin}/health`,
      env: {
        DATABASE_URL: databaseUrl,
        CORS_ORIGINS: JSON.stringify([`http://localhost:${WEB_PORT}`]),
        // POST /auth/test-login: sign in without Google (saved.spec.ts).
        ENABLE_TEST_LOGIN: "true",
      },
      // Locally, an existing server on this port is reused as-is (3100/8100).
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
    },
    {
      // Production build: Next 16 locks .next/dev, so a second `next dev` would clash.
      // This build bakes NEXT_PUBLIC_API_URL=:8100 into .next; run `npm run build` again
      // before a manual `npm run start`.
      command: `npm run build && npm run start -- -p ${WEB_PORT}`,
      url: `http://localhost:${WEB_PORT}`,
      env: {
        NEXT_PUBLIC_API_URL: `http://localhost:${API_PORT}`,
        API_SERVER_URL: apiOrigin,
      },
      // Locally, an existing server on this port is reused as-is (3100/8100).
      reuseExistingServer: !process.env.CI,
      timeout: 180_000,
    },
  ],
});
