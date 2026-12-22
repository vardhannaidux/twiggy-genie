import AxeBuilder from "@axe-core/playwright";
import type { Page } from "@playwright/test";

import { expect, say, signedIn, test } from "./helpers";

const accessible = async (page: Page) => {
  const { violations } = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"])
    .analyze();
  expect(violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(" ")).join(", ")}`)).toEqual([]);
};

test("every page passes automatic accessibility checks @layout", async ({ page }) => {
  test.setTimeout(60_000);
  // Animations finish at once, so colours are measured as people read them.
  await page.emulateMedia({ reducedMotion: "reduce" });
  for (const path of ["/", "/login", "/signup"]) {
    await page.goto(path);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    await accessible(page);
  }
  const { call } = await signedIn(page, { budget: 900, allergens: ["peanuts"] });
  await page.goto("/menu");
  await page.getByRole("button", { name: /^Add / }).first().click();
  await expect(page.getByTestId("toaster")).toContainText("is in your cart");
  await accessible(page);
  await page.goto("/profile");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await accessible(page);
  await call("DELETE", "/api/cart");
  await page.goto("/genie");
  await say(page, "Order 4 of biryani");
  await expect(page.getByTestId("review")).toHaveCount(1);
  await accessible(page);
  await page.goto("/orders");
  await expect(page.getByRole("heading", { name: "No orders yet" })).toBeVisible();
  await accessible(page);
});

test("home: the page's own layout does not shift while loading or scrolling @layout", async ({ page }) => {
  await page.addInitScript(() => {
    Object.assign(window, { shift: 0 });
    new PerformanceObserver((list) => {
      for (const entry of list.getEntries() as (PerformanceEntry & { value: number; hadRecentInput: boolean })[]) {
        if (!entry.hadRecentInput) (window as unknown as { shift: number }).shift += entry.value;
      }
    }).observe({ type: "layout-shift", buffered: true });
  });
  await page.goto("/", { waitUntil: "networkidle" });
  const end = await page.evaluate(() => document.documentElement.scrollHeight);
  for (let y = 0; y < end; y += 500) {
    await page.evaluate((top) => scrollTo({ top, behavior: "instant" }), y);
    await page.waitForTimeout(40);
  }
  // Under 0.1 is what Google calls good.
  expect(await page.evaluate(() => (window as unknown as { shift: number }).shift)).toBeLessThan(0.1);
  const broken = await page
    .locator("img")
    .evaluateAll((all) =>
      (all as HTMLImageElement[]).filter((i) => i.checkVisibility() && i.complete && !i.naturalWidth).map((i) => i.src),
    );
  expect(broken).toEqual([]);
});

test("home: the taste demo follows the same rules as the server @layout", async ({ page }) => {
  await page.goto("/");
  const demo = page.locator("#taste");
  const count = demo.getByTestId("demo-count");
  await expect(count).toContainText("9of 12");
  await demo.getByRole("button", { name: "Jain" }).click();
  await demo.getByRole("button", { name: "Dairy" }).click();
  const kept = demo.locator("[data-fits=true]");
  // Judge the same dishes with the real menu and the real rules.
  const { call } = await signedIn(page, { diet: "jain", allergens: ["dairy"] });
  const all = await demo.locator("li h3").allTextContents();
  expect(all).toHaveLength(12);
  const safe = await kept.locator("h3").allTextContents();
  expect(safe.sort()).toEqual(["Millet Khichdi", "Peanut Chikki", "Quinoa Salad"]);
  const sample = [
    ["D2329", true],
    ["D2026", false],
  ] as const;
  for (const [id, expected] of sample) {
    const answer = await call("POST", "/api/cart/items", { dish_id: id, replace_cart: true });
    expect(Boolean(answer.items)).toBe(expected);
  }
});

test("home: the header leads to every section", async ({ page }) => {
  const nav = page.getByRole("navigation", { name: "Sections" });
  for (const [label, id] of [
    ["How it works", "how"],
    ["Your taste", "taste"],
    ["What to ask", "ask"],
    ["Safety", "rules"],
  ]) {
    await page.goto("/");
    await nav.getByRole("link", { name: label }).click();
    await expect(page.locator(`#${id}`)).toBeInViewport();
  }
});

test("home: the phone menu opens, closes and moves", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "Menu" }).click();
  await page.getByRole("dialog").getByRole("link", { name: "Safety" }).click();
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await expect(page.locator("#rules")).toBeInViewport();
});

test("sign-up explains each mistake beside its field and can show the password", async ({ page }) => {
  await page.goto("/signup");
  await page.getByRole("button", { name: "Create account" }).click();
  for (const message of ["Enter an email address", "Use at least 8 characters", "Choose what you eat"]) {
    await expect(page.getByText(message)).toBeVisible();
  }
  await expect(page.locator("#city-error")).toBeVisible();
  await expect(page.getByLabel("Email")).toBeFocused();
  await page.getByLabel(/Budget/).fill("12.5");
  await expect(page.getByText("Use whole rupees")).toBeVisible();

  const password = page.getByLabel("Password", { exact: true });
  await password.fill("not-a-real-one");
  await expect(password).toHaveAttribute("type", "password");
  await page.getByRole("button", { name: "Show password" }).click();
  await expect(password).toHaveAttribute("type", "text");
  await page.getByRole("button", { name: "Hide password" }).click();
  await expect(password).toHaveAttribute("type", "password");
});

test("menu filters are applied by the server and can be undone", async ({ page }) => {
  await signedIn(page);
  await page.goto("/menu");
  const status = page.getByRole("status");
  await expect(status).toContainText(/\d+ restaurant/);
  const everything = await status.textContent();
  const asked = page.waitForRequest((r) => /diet=veg/.test(r.url()) && /cuisine=Biryani/.test(r.url()));
  await page.getByRole("button", { name: "Veg only" }).click();
  await page.getByRole("button", { name: "Biryani", exact: true }).click();
  await asked;
  await expect(page.getByTestId("restaurant").first()).toContainText("Biryani");
  await expect(status).toContainText(/\d+ restaurant/);
  await expect(page.getByRole("img", { name: "Non-veg" })).toHaveCount(0);
  await page.getByRole("button", { name: "Veg only" }).click();
  await page.getByRole("button", { name: "Biryani", exact: true }).click();
  await expect(status).toHaveText(everything!);
});

test("phones get tabs at the bottom that go everywhere", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await signedIn(page);
  await page.goto("/genie");
  const tabs = page.getByRole("navigation", { name: "Main" });
  await expect(tabs).toBeVisible();
  const box = await tabs.boundingBox();
  expect(box!.y + box!.height).toBeCloseTo(844, 0);
  for (const [label, path] of [
    ["Menu", "/menu"],
    ["Orders", "/orders"],
    ["Profile", "/profile"],
    ["Genie", "/genie"],
  ]) {
    await tabs.getByRole("link", { name: label }).click();
    await expect(page).toHaveURL(new RegExp(`${path}$`));
    await expect(tabs.getByRole("link", { name: label })).toHaveAttribute("aria-current", "page");
  }
});
