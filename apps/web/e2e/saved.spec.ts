import { expect, test, type Page } from "@playwright/test";

// `localhost`, not 127.0.0.1: the session cookie must reach the web app on localhost:3100 too.
const API_URL = "http://localhost:8100";
const SHAWL = "Women's Pashmina Shawl";

async function signIn(page: Page) {
  const email = `e2e-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@example.com`;
  const response = await page.request.post(`${API_URL}/auth/test-login`, {
    data: { email, name: "Saved Tester" },
  });
  expect(response.ok()).toBe(true);
}

test("saving while signed out asks to sign in", async ({ page }) => {
  await page.goto("/deals?q=pashmina");

  await page.getByRole("button", { name: `Save ${SHAWL}` }).click();

  const dialog = page.getByRole("dialog", {
    name: "Sign in to save this offer",
  });
  await expect(dialog).toBeVisible();
  await expect(
    dialog.getByRole("button", { name: "Continue with Google" }),
  ).toBeVisible();
  await dialog.getByRole("button", { name: "Not now, keep browsing" }).click();
  await expect(dialog).toBeHidden();
});

test("the Saved screen asks a signed-out visitor to sign in", async ({
  page,
}) => {
  await page.goto("/saved");
  await expect(
    page.getByRole("heading", { name: "Sign in to see your saved offers" }),
  ).toBeVisible();
});

test("save an offer, see it in Saved, remove it and undo", async ({ page }) => {
  await signIn(page);
  await page.goto("/deals?q=pashmina");

  await page.getByRole("button", { name: `Save ${SHAWL}` }).click();
  const toast = page.getByRole("status").filter({ hasText: "Saved." });
  await expect(toast).toBeVisible();
  await expect(
    page.getByRole("button", { name: `Remove ${SHAWL} from saved` }),
  ).toHaveAttribute("aria-pressed", "true");

  await toast.getByRole("link", { name: "View saved" }).click();
  await expect(page).toHaveURL("/saved");
  await expect(page.getByText("1 saved offer.")).toBeVisible();
  const item = page.getByRole("listitem").filter({ hasText: SHAWL });
  await expect(item).toContainText("Same price as when saved");

  await item.getByRole("button", { name: `Remove ${SHAWL}` }).click();
  await expect(
    page.getByRole("heading", { name: "Nothing saved yet" }),
  ).toBeVisible();
  await page.getByRole("status").getByRole("button", { name: "Undo" }).click();
  await expect(
    page.getByRole("listitem").filter({ hasText: SHAWL }),
  ).toBeVisible();

  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page).toHaveURL("/");
  await page.goto("/saved");
  await expect(
    page.getByRole("heading", { name: "Sign in to see your saved offers" }),
  ).toBeVisible();
});
