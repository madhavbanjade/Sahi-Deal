import { expect, test } from "@playwright/test";

// Data comes from `sahi_deal.db.e2e_seed`, run by the API webServer in playwright.config.ts:
// the demo store's sample deals plus 30 "E2E Snack Pack" deals, so /deals has two pages.

test("home shows top discounts and links to all deals", async ({ page }) => {
  await page.goto("/");

  await expect(
    page.getByRole("heading", { level: 1, name: /Verified offers/ }),
  ).toBeVisible();
  const top = page.getByRole("region", { name: "Top discounts" });
  await expect(top.getByRole("article")).toHaveCount(6);
  // Biggest discount first: the sample earbuds are 40% off (4,999 to 2,999).
  await expect(top.getByRole("article").first()).toContainText("40% off");

  await top.getByRole("link", { name: "See all deals" }).click();
  await expect(page).toHaveURL("/deals");
  await expect(page.getByRole("heading", { name: "All deals" })).toBeVisible();
});

test("deals grid paginates", async ({ page }) => {
  await page.goto("/deals");

  const pagination = page.getByRole("navigation", { name: "Pagination" });
  await expect(page.getByRole("article")).toHaveCount(24);
  await expect(pagination.getByText(/Page 1 of 2/)).toBeVisible();

  await pagination.getByRole("link", { name: "Next" }).click();
  await expect(page).toHaveURL("/deals?page=2");
  await expect(pagination.getByText(/Page 2 of 2/)).toBeVisible();
  await expect(pagination.getByRole("link", { name: "Next" })).toHaveCount(0);

  await pagination.getByRole("link", { name: "Previous" }).click();
  await expect(page).toHaveURL("/deals");
});

test("deal card shows prices, store and source site", async ({ page }) => {
  await page.goto("/deals?q=Pashmina");

  const card = page.getByRole("article").filter({ hasText: "Pashmina" });
  await expect(card).toContainText("30% off");
  await expect(card).toContainText("Rs 5,950");
  await expect(card).toContainText("Rs 8,500");
  await expect(card).toContainText("Demo Store · Kathmandu");
  await expect(card).toContainText("example.com");
  await expect(card.getByRole("link", { name: /Visit store/ })).toHaveAttribute(
    "href",
    "https://example.com/products/clo-002",
  );
});

test("home search with no match shows the empty state", async ({ page }) => {
  await page.goto("/");

  const hero = page.getByRole("main").getByRole("search");
  await hero.getByRole("searchbox", { name: "Search deals" }).fill("zzqx");
  await hero.getByRole("button", { name: "Search" }).click();

  await expect(page).toHaveURL("/deals?q=zzqx");
  await expect(
    page.getByRole("heading", { name: "No deals found" }),
  ).toBeVisible();
  await page.getByRole("link", { name: "See all deals" }).click();
  await expect(page).toHaveURL("/deals");
});

test("category tile opens that category", async ({ page }) => {
  await page.goto("/");

  await page
    .getByRole("region", { name: "Shop by category" })
    .getByRole("link", { name: /Electronics/ })
    .click();

  await expect(page).toHaveURL("/deals?category=electronics");
  await expect(
    page.getByRole("heading", { name: "Electronics deals" }),
  ).toBeVisible();
  await expect(page.getByRole("article")).toHaveCount(5);
});

test("page past the last one and over-limit params show an empty state", async ({
  page,
}) => {
  await page.goto(`/deals?page=5000&q=${"a".repeat(150)}`);
  await expect(page.getByRole("heading", { name: /^Deals for/ })).toBeVisible();

  await page.goto("/deals?page=3");
  await expect(
    page.getByRole("heading", { name: "No more deals" }),
  ).toBeVisible();
  await page.getByRole("link", { name: "Back to the first page" }).click();
  await expect(page).toHaveURL("/deals");
});

test("search, filter, sort and open a deal", async ({ page }) => {
  await page.goto("/");

  const header = page.getByRole("banner");
  await header.getByRole("searchbox", { name: "Search deals" }).fill("inch");
  await header.getByRole("button", { name: "Search" }).click();
  await expect(page).toHaveURL("/deals?q=inch");

  // Electronics over Rs 10,000 leaves the TV (26,900) and the laptop (84,500).
  const filters = page.getByRole("form", { name: "Filters" });
  await filters.getByRole("radio", { name: "Electronics" }).check();
  await filters
    .getByRole("spinbutton", { name: "Minimum price" })
    .fill("10000");
  await filters.getByRole("button", { name: "Apply filters" }).click();
  await expect(page).toHaveURL(
    "/deals?q=inch&category=electronics&min_price=10000",
  );
  const cards = page.getByRole("article");
  await expect(cards).toHaveCount(2);
  await expect(cards.first()).toContainText("Smart TV");

  await page.getByLabel("Sort by").selectOption("price_desc");
  await expect(page).toHaveURL(
    "/deals?q=inch&category=electronics&min_price=10000&sort=price_desc",
  );
  await expect(cards.first()).toContainText("Laptop");
  // Filters keep their values after navigating.
  await expect(
    filters.getByRole("spinbutton", { name: "Minimum price" }),
  ).toHaveValue("10000");

  await cards
    .first()
    .getByRole("link", { name: /^15.6-inch Laptop/ })
    .click();
  await expect(page).toHaveURL(/\/deals\/\d+$/);
  await expect(
    page.getByRole("heading", { level: 1, name: /Laptop, Core i5/ }),
  ).toBeVisible();
  await expect(page.getByRole("region", { name: "Price" })).toContainText(
    "Rs 84,500",
  );
  await expect(page.getByRole("link", { name: /Go to store/ })).toHaveAttribute(
    "href",
    "https://example.com/products/ele-003",
  );
});

test("unknown deal shows not found", async ({ page }) => {
  await page.goto("/deals/999999999");
  await expect(
    page.getByRole("heading", { name: "Deal not found" }),
  ).toBeVisible();

  await page.goto("/deals/abc");
  await expect(
    page.getByRole("heading", { name: "Deal not found" }),
  ).toBeVisible();
});
