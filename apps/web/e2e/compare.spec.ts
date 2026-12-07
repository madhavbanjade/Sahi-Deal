import { expect, test } from "@playwright/test";

// The seed sells "E2E Wireless Earbuds Pro" at Second Shop (2,899) and Demo Store (3,299),
// with 30 days of prices falling to 2,899.
const PRODUCT = "E2E Wireless Earbuds Pro";

test("compare lists every shop, cheapest first, with the 30-day chart", async ({
  page,
}) => {
  await page.goto("/compare");
  await page.getByLabel("Product to compare").fill(PRODUCT);
  await page.getByRole("button", { name: "Compare", exact: true }).click();
  await expect(page).toHaveURL(/\/compare\?q=E2E/);

  const summary = page.getByRole("region", { name: "Product summary" });
  await expect(summary.getByRole("heading", { name: PRODUCT })).toBeVisible();
  await expect(summary).toContainText("Found in 2 shops");
  await expect(summary).toContainText("Rs 400");

  const rows = page
    .getByRole("region", { name: "Every shop's price" })
    .getByRole("row");
  await expect(rows.nth(1)).toContainText("Second Shop");
  await expect(rows.nth(1)).toContainText("Lowest");
  await expect(rows.nth(2)).toContainText("Demo Store");

  const chart = page.getByRole("img", {
    name: /^Lowest price over the last 29 days/,
  });
  await expect(chart).toBeVisible();
  await chart.hover();
  await expect(
    page.getByRole("region", { name: "Lowest price, last 30 days" }),
  ).toContainText("days ago");
});

test("sorting shops by discount keeps the search", async ({ page }) => {
  await page.goto(`/compare?q=${encodeURIComponent(PRODUCT)}`);

  await page
    .getByRole("navigation", { name: "Sort shops" })
    .getByRole("link", { name: "Biggest discount" })
    .click();

  await expect(page).toHaveURL(/sort=discount/);
  await expect(page.getByRole("row").nth(1)).toContainText("Second Shop");
});

test("price alert checks the form, then saves", async ({ page }) => {
  await page.goto(`/compare?q=${encodeURIComponent(PRODUCT)}`);
  const alert = page.getByRole("region", { name: "Wait for a better price?" });

  await alert.getByLabel("Email").fill("ram@gmail");
  await alert.getByLabel("Alert me below (Rs)").fill("abc");
  await alert.getByRole("button", { name: "Set price alert" }).click();
  await expect(
    alert.getByText("Add the end of your email, like ram@gmail.com"),
  ).toBeVisible();
  await expect(alert.getByText("Use numbers only, like 2700")).toBeVisible();
  await expect(alert.getByLabel("Email")).toBeFocused();

  await alert.getByLabel("Email").fill(`e2e-${Date.now()}@example.com`);
  await alert.getByLabel("Alert me below (Rs)").fill("2,700");
  await alert.getByRole("button", { name: "Set price alert" }).click();
  await expect(alert.getByRole("status")).toContainText("We'll email you");
});

test("nothing to compare shows the empty state", async ({ page }) => {
  await page.goto("/compare?q=zzqx");
  await expect(
    page.getByRole("heading", { name: "No offers for this yet." }),
  ).toBeVisible();
});
