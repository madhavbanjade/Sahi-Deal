import { expect, test } from "@playwright/test";

// Data comes from `sahi_deal.db.e2e_seed`, run by the API webServer in playwright.config.ts:
// the demo store's sample deals, 30 "E2E Snack Pack" deals and the compare earbuds at two shops.

test("home search opens the deals for that term", async ({ page }) => {
  await page.goto("/");

  await expect(
    page.getByRole("heading", { level: 1, name: "What's cheap today?" }),
  ).toBeVisible();
  const hero = page.getByRole("main").getByRole("search");
  await hero
    .getByRole("searchbox", { name: "What do you want to buy?" })
    .fill("pashmina");
  await hero.getByRole("button", { name: "Find best price" }).click();

  await expect(page).toHaveURL("/deals?q=pashmina");
  await expect(
    page.getByRole("heading", { level: 1, name: "Results for “pashmina”." }),
  ).toBeVisible();
  await expect(
    page.getByRole("region", { name: "Results" }).getByRole("listitem"),
  ).toHaveCount(1);
});

test("deals load more keeps the earlier pages", async ({ page }) => {
  await page.goto("/deals");

  const results = page.getByRole("region", { name: "Results" });
  const cards = results.getByRole("list").first().getByRole("listitem");
  await expect(cards).toHaveCount(24);

  await results.getByRole("link", { name: "Load more offers" }).click();
  await expect(page).toHaveURL("/deals?page=2");
  await expect(cards.nth(24)).toBeVisible();
  await expect(results.getByText(/^You've seen (\d+) of \1$/)).toBeVisible();
  await expect(
    results.getByRole("link", { name: "Load more offers" }),
  ).toHaveCount(0);
});

test("filters, active chips and sort live in the URL", async ({ page }) => {
  await page.goto("/deals");

  const filters = page.getByRole("complementary", { name: "Filters" });
  await filters.getByRole("radio", { name: "40% or more" }).check();
  await expect(page).toHaveURL("/deals?min_discount=40");
  const results = page.getByRole("region", { name: "Results" });
  // The sample earbuds are 40% off (4,999 to 2,999); snack packs are only 10% off.
  await expect(
    results.getByRole("link", { name: "Wireless Earbuds with Charging Case" }),
  ).toBeVisible();
  await expect(results.getByText("E2E Snack Pack")).toHaveCount(0);

  await page.getByLabel("Sort by").selectOption("price_asc");
  await expect(page).toHaveURL("/deals?min_discount=40&sort=price_asc");

  await results
    .getByRole("link", { name: "Remove filter 40% or more off" })
    .click();
  await expect(page).toHaveURL("/deals?sort=price_asc");
  await expect(
    filters.getByRole("radio", { name: "Any discount" }),
  ).toBeChecked();
});

test("a category pill shows only that category", async ({ page }) => {
  await page.goto("/deals");

  await page
    .getByRole("navigation", { name: "Category" })
    .getByRole("link", { name: /^Electronics/ })
    .click();

  await expect(page).toHaveURL("/deals?category=electronics");
  await expect(page.getByRole("region", { name: "Results" })).not.toContainText(
    "Snack Pack",
  );
});

test("a header category link opens that category", async ({ page }) => {
  await page.goto("/");

  await page
    .getByRole("navigation", { name: "Main" })
    .getByRole("link", { name: "Clothing" })
    .click();

  await expect(page).toHaveURL("/deals?category=clothing");
  await expect(
    page.getByRole("heading", { level: 1, name: "Clothing." }),
  ).toBeVisible();
});

test("a subcategory chip narrows a category and the pill clears it", async ({
  page,
}) => {
  await page.goto("/deals");
  await page
    .getByRole("navigation", { name: "Category" })
    .getByRole("link", { name: /^Food/ })
    .click();
  await expect(page).toHaveURL("/deals?category=food");

  await page
    .getByRole("navigation", { name: "Types of Food" })
    .getByRole("link", { name: /^Bakery/ })
    .click();

  await expect(page).toHaveURL("/deals?category=food&subcategory=bakery");
  const results = page.getByRole("region", { name: "Results" });
  await expect(results.getByText("E2E Snack Pack").first()).toBeVisible();
  await expect(results.getByText("Wireless Earbuds")).toHaveCount(0);

  await page
    .getByRole("navigation", { name: "Category" })
    .getByRole("link", { name: /^Electronics/ })
    .click();
  await expect(page).toHaveURL("/deals?category=electronics");
});

test("brand and location filters live in the URL and clear together", async ({
  page,
}) => {
  await page.goto("/deals");
  const filters = page.getByRole("complementary", { name: "Filters" });

  await filters.getByLabel("Brand").selectOption("E2E Foods");
  await expect(page).toHaveURL("/deals?brand=E2E+Foods");
  await filters.getByLabel("Location").selectOption("Kathmandu");
  await expect(page).toHaveURL("/deals?brand=E2E+Foods&area=Kathmandu");
  await expect(
    page.getByRole("link", { name: "Remove filter E2E Foods" }),
  ).toBeVisible();
  await expect(
    page.getByRole("link", { name: "Remove filter Kathmandu" }),
  ).toBeVisible();

  await page.reload();
  await expect(filters.getByLabel("Brand")).toHaveValue("E2E Foods");
  await expect(filters.getByLabel("Location")).toHaveValue("Kathmandu");

  await filters.getByRole("button", { name: "Clear all" }).click();
  await expect(page).toHaveURL("/deals");
});

test("home shows the offer rails and New today opens a filtered list", async ({
  page,
}) => {
  await page.goto("/");

  for (const name of ["Ending soon", "Biggest discounts", "New today"]) {
    await expect(page.getByRole("heading", { level: 2, name })).toBeVisible();
  }

  await page.getByRole("link", { name: "See all new offers" }).click();
  await expect(page).toHaveURL("/deals?new_today=true&sort=newest");
  await page.getByRole("link", { name: "Remove filter New today" }).click();
  await expect(page).toHaveURL("/deals?sort=newest");
});

test("a sale that is no longer running can be removed", async ({ page }) => {
  await page.goto("/deals?sale=no-longer-running");

  await expect(
    page
      .getByRole("region", { name: "Results" })
      .getByText("No offers match these filters. Try removing one."),
  ).toBeVisible();
  await page.getByRole("link", { name: "Remove filter Ended sale" }).click();
  await expect(page).toHaveURL("/deals");
});

test.describe("on a phone", () => {
  test.use({ viewport: { width: 375, height: 800 } });

  test("filters start folded and open with the button", async ({ page }) => {
    await page.goto("/deals");
    const filters = page.getByRole("complementary", { name: "Filters" });
    const radio = filters.getByRole("radio", { name: "40% or more" });
    await expect(radio).toBeHidden();

    await filters.getByRole("button", { name: "Show filters" }).click();
    await expect(radio).toBeVisible();
    await expect(
      filters.getByRole("button", { name: "Hide filters" }),
    ).toHaveAttribute("aria-expanded", "true");

    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth - window.innerWidth,
    );
    expect(overflow).toBeLessThanOrEqual(0);
  });
});

test("a deal card opens the offer with its shop link", async ({ page }) => {
  await page.goto("/deals?q=pashmina");

  const card = page
    .getByRole("region", { name: "Results" })
    .getByRole("listitem");
  await expect(card).toContainText("30% off");
  await expect(card).toContainText("Rs 5,950");
  await expect(card).toContainText("Rs 8,500");
  await card.getByRole("link", { name: "Women's Pashmina Shawl" }).click();

  await expect(page).toHaveURL(/\/deals\/\d+$/);
  await expect(
    page.getByRole("heading", { level: 1, name: "Women's Pashmina Shawl" }),
  ).toBeVisible();
  await expect(
    page.getByRole("link", { name: /^Go to Demo Store/ }),
  ).toHaveAttribute("href", "https://example.com/products/clo-002");
  await expect(
    page.getByRole("region", { name: "Offer details" }),
  ).toContainText("No end date");
});

test("report a wrong offer", async ({ page }) => {
  await page.goto("/deals?q=pashmina");
  await page.getByRole("link", { name: "Women's Pashmina Shawl" }).click();

  await page.getByRole("button", { name: "Report a wrong offer" }).click();
  await page.getByLabel("What looks wrong?").fill("The shop shows Rs 6,200.");
  await page.getByRole("button", { name: "Send report" }).click();

  await expect(page.getByText("Thanks. We'll check this offer")).toBeVisible();
});

test("a search with no match explains why", async ({ page }) => {
  await page.goto("/deals?q=zzqx");
  await expect(page.getByText("No offers for this yet.")).toBeVisible();
});

test("missing offers and pages show the 404 screens", async ({ page }) => {
  await page.goto("/deals/999999999");
  await expect(
    page.getByRole("heading", { name: "This offer has ended" }),
  ).toBeVisible();

  const response = await page.goto("/no-such-page");
  expect(response?.status()).toBe(404);
  await expect(
    page.getByRole("heading", { name: "This page has left the shelf." }),
  ).toBeVisible();
  await page
    .getByRole("main")
    .getByRole("link", { name: "See all deals" })
    .click();
  await expect(page).toHaveURL("/deals");
});

test("newsletter signup in the footer", async ({ page }) => {
  await page.goto("/");

  const footer = page.getByRole("contentinfo");
  await footer
    .getByLabel("Email address")
    .fill(`e2e-${Date.now()}@example.com`);
  await footer.getByRole("button", { name: "Send me deals" }).click();

  await expect(footer.getByRole("status")).toContainText("You're on the list.");
});
