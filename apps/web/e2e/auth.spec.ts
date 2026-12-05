import { expect, test, type APIRequestContext } from "@playwright/test";

const API_URL = "http://127.0.0.1:8100";
const PASSWORD = "correct-horse-battery";
const TERMS_NAME = /I agree to the Terms and Privacy Policy/;
const TERMS_ERROR = "Please accept the Terms and Privacy Policy to continue.";

function uniqueEmail(): string {
  return `e2e-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@example.com`;
}

async function signupViaApi(
  request: APIRequestContext,
  user: { email: string; password: string; display_name: string },
) {
  const response = await request.post(`${API_URL}/auth/signup`, { data: user });
  expect(response.status()).toBe(201);
}

test("signup, sign out, sign in flow", async ({ page }) => {
  const email = uniqueEmail();
  const displayName = "Flow Tester";

  await page.goto("/signup");
  await page.getByLabel("Full name").fill(displayName);
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("checkbox", { name: TERMS_NAME }).check();
  await page.getByRole("button", { name: "Create account" }).click();

  const header = page.getByRole("banner");
  await expect(page).toHaveURL("/");
  await expect(header.getByText(displayName)).toBeVisible();
  await expect(header.getByRole("button", { name: "Sign out" })).toBeVisible();

  await page.reload();
  await expect(header.getByText(displayName)).toBeVisible();

  await header.getByRole("button", { name: "Sign out" }).click();
  await expect(header.getByRole("link", { name: "Sign in" })).toBeVisible();
  await expect(header.getByRole("link", { name: "Sign up" })).toBeVisible();

  await header.getByRole("link", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/login$/);
  const main = page.getByRole("main");
  await main.getByLabel("Email").fill(email);
  await main.getByLabel("Password").fill(PASSWORD);
  await main.getByRole("button", { name: "Sign in" }).click();

  await expect(page).toHaveURL("/");
  await expect(header.getByText(displayName)).toBeVisible();
});

test("login with wrong password shows inline error", async ({
  page,
  request,
}) => {
  const email = uniqueEmail();
  await signupViaApi(request, {
    email,
    password: PASSWORD,
    display_name: "Wrong Pass",
  });

  await page.goto("/login");
  const main = page.getByRole("main");
  await main.getByLabel("Email").fill(email);
  await main.getByLabel("Password").fill("not-the-password");
  await main.getByRole("button", { name: "Sign in" }).click();

  await expect(main.getByRole("alert")).toContainText(
    "Invalid email or password",
  );
  await expect(page).toHaveURL(/\/login$/);

  await page.goto("/");
  const header = page.getByRole("banner");
  await expect(header.getByRole("link", { name: "Sign in" })).toBeVisible();
  await expect(header.getByRole("button", { name: "Sign out" })).toHaveCount(0);
});

test("signup with taken email shows inline error", async ({
  page,
  request,
}) => {
  const email = uniqueEmail();
  await signupViaApi(request, {
    email,
    password: PASSWORD,
    display_name: "First Owner",
  });

  await page.goto("/signup");
  const main = page.getByRole("main");
  await main.getByLabel("Full name").fill("Second Owner");
  await main.getByLabel("Email").fill(email);
  await main.getByLabel("Password").fill(PASSWORD);
  await main.getByRole("checkbox", { name: TERMS_NAME }).check();
  await main.getByRole("button", { name: "Create account" }).click();

  await expect(main.getByText("Email is already registered")).toBeVisible();
  await expect(main.getByLabel("Email")).toHaveAccessibleDescription(
    /Email is already registered/,
  );
  await expect(page).toHaveURL(/\/signup$/);
});

test("signup with short password shows client error", async ({ page }) => {
  await page.goto("/signup");
  const main = page.getByRole("main");
  await main.getByLabel("Full name").fill("Short Pass");
  await main.getByLabel("Email").fill(uniqueEmail());
  await main.getByLabel("Password").fill("1234567");
  await main.getByRole("checkbox", { name: TERMS_NAME }).check();
  await main.getByRole("button", { name: "Create account" }).click();

  await expect(main.getByText(/8 characters/i)).toBeVisible();
  await expect(page).toHaveURL(/\/signup$/);
});

test("signup with email rejected by api shows field error", async ({
  page,
}) => {
  await page.goto("/signup");
  const main = page.getByRole("main");
  await main.getByLabel("Full name").fill("Bad Email");
  await main.getByLabel("Email").fill("a@b");
  await main.getByLabel("Password").fill(PASSWORD);
  await main.getByRole("checkbox", { name: TERMS_NAME }).check();
  await main.getByRole("button", { name: "Create account" }).click();

  await expect(main.getByLabel("Email")).not.toHaveAccessibleDescription("");
  await expect(page).toHaveURL(/\/signup$/);
});

test("login when api unreachable shows server error", async ({ page }) => {
  await page.route("http://localhost:8100/auth/login", (route) =>
    route.abort(),
  );

  await page.goto("/login");
  const main = page.getByRole("main");
  await main.getByLabel("Email").fill(uniqueEmail());
  await main.getByLabel("Password").fill(PASSWORD);
  await main.getByRole("button", { name: "Sign in" }).click();

  await expect(main.getByRole("alert")).toContainText(
    "Can't reach the server. Try again.",
  );
  await expect(page).toHaveURL(/\/login$/);
});

test("signup when api unreachable shows server error", async ({ page }) => {
  await page.route("http://localhost:8100/auth/signup", (route) =>
    route.abort(),
  );

  await page.goto("/signup");
  const main = page.getByRole("main");
  await main.getByLabel("Full name").fill("Offline Tester");
  await main.getByLabel("Email").fill(uniqueEmail());
  await main.getByLabel("Password").fill(PASSWORD);
  await main.getByRole("checkbox", { name: TERMS_NAME }).check();
  await main.getByRole("button", { name: "Create account" }).click();

  await expect(main.getByRole("alert")).toContainText(
    "Can't reach the server. Try again.",
  );
  await expect(page).toHaveURL(/\/signup$/);
  await expect(main.getByLabel("Full name")).toBeFocused();
});

test("header signed out shows sign in and sign up links", async ({ page }) => {
  await page.goto("/");
  const header = page.getByRole("banner");
  await expect(header.getByRole("link", { name: "Sign in" })).toHaveAttribute(
    "href",
    "/login",
  );
  await expect(header.getByRole("link", { name: "Sign up" })).toHaveAttribute(
    "href",
    "/signup",
  );
  await expect(header.getByRole("button", { name: "Sign out" })).toHaveCount(0);
});

test("signup without accepting terms shows error", async ({ page }) => {
  await page.goto("/signup");
  const main = page.getByRole("main");
  await main.getByLabel("Full name").fill("No Terms");
  await main.getByLabel("Email").fill(uniqueEmail());
  await main.getByLabel("Password").fill(PASSWORD);
  await main.getByRole("button", { name: "Create account" }).click();

  await expect(
    main.getByRole("checkbox", { name: TERMS_NAME }),
  ).toHaveAccessibleDescription(TERMS_ERROR);
  await expect(page).toHaveURL(/\/signup$/);

  await page.goto("/");
  const header = page.getByRole("banner");
  await expect(header.getByRole("link", { name: "Sign in" })).toBeVisible();
  await expect(header.getByRole("button", { name: "Sign out" })).toHaveCount(0);
});

test("auth tabs switch between sign in and sign up", async ({ page }) => {
  await page.goto("/login");
  const tabs = page.getByRole("navigation", { name: "Account" });
  await expect(tabs.getByRole("link", { name: "Sign in" })).toHaveAttribute(
    "aria-current",
    "page",
  );

  await tabs.getByRole("link", { name: "Sign up" }).click();
  await expect(page).toHaveURL(/\/signup$/);
  await expect(tabs.getByRole("link", { name: "Sign up" })).toHaveAttribute(
    "aria-current",
    "page",
  );
});

test("auth page back to offers goes home", async ({ page }) => {
  await page.goto("/login");
  await page
    .getByRole("banner")
    .getByRole("link", { name: "Back to offers" })
    .click();
  await expect(page).toHaveURL("/");
});

test("not found page shows site header", async ({ page }) => {
  const response = await page.goto("/does-not-exist");
  expect(response?.status()).toBe(404);

  const header = page.getByRole("banner");
  await expect(header.getByRole("link", { name: "Sign in" })).toBeVisible();
  await expect(header.getByRole("link", { name: "Sign up" })).toBeVisible();
  await expect(page.getByRole("main")).toHaveCount(1);
});

test("coming soon controls are disabled", async ({ page }) => {
  await page.goto("/login");
  const main = page.getByRole("main");
  await expect(
    main.getByRole("button", { name: "Continue with Google" }),
  ).toBeDisabled();
  await expect(
    main.getByRole("checkbox", { name: "Keep me signed in" }),
  ).toBeDisabled();
  await expect(
    main.getByRole("button", { name: "Forgot password?" }),
  ).toBeDisabled();

  await page.goto("/signup");
  await expect(
    page
      .getByRole("main")
      .getByRole("button", { name: "Continue with Google" }),
  ).toBeDisabled();
});

test("auth page titles include brand", async ({ page }) => {
  await page.goto("/login");
  await expect(page).toHaveTitle(/Sign in · Sahi Deal/);
  await page.goto("/signup");
  await expect(page).toHaveTitle(/Create account · Sahi Deal/);
});

test.describe("mobile viewport", () => {
  test.use({ viewport: { width: 390, height: 844 } });

  test("auth page back to offers on mobile goes home", async ({ page }) => {
    await page.goto("/login");
    const link = page
      .getByRole("banner")
      .getByRole("link", { name: "Back to offers" });
    await expect(link).toHaveCount(1);
    await link.click();
    await expect(page).toHaveURL("/");
  });

  test("mobile signup form works", async ({ page }) => {
    const displayName = "Mobile Tester";
    await page.goto("/signup");
    const main = page.getByRole("main");
    await main.getByLabel("Full name").fill(displayName);
    await main.getByLabel("Email").fill(uniqueEmail());
    await main.getByLabel("Password").fill(PASSWORD);
    await main.getByRole("checkbox", { name: TERMS_NAME }).check();
    await main.getByRole("button", { name: "Create account" }).click();

    const header = page.getByRole("banner");
    await expect(page).toHaveURL("/");
    await expect(header.getByText(displayName)).toBeVisible();
    await expect(
      header.getByRole("button", { name: "Sign out" }),
    ).toBeVisible();
  });
});
