import type { Page, TestInfo } from "@playwright/test";

import { expect, say, signedIn, test } from "./helpers";

/** Saves pictures for the README when SCREENSHOTS=1. */
const shot = async (page: Page, info: TestInfo, name: string) => {
  if (!process.env.SCREENSHOTS) return;
  await page.screenshot({ path: `screenshots/${name}-${info.project.name}.jpg`, type: "jpeg", quality: 82 });
};

const fits = async (page: Page) => {
  const extra = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(extra, "the page must not scroll sideways").toBeLessThanOrEqual(0);
};

const visibleFrame = (page: Page) =>
  page
    .locator("section [data-frame]")
    .evaluateAll((frames) =>
      frames
        .filter((f) => getComputedStyle(f).visibility === "visible" && Number(getComputedStyle(f).opacity) > 0.9)
        .map((f) => (f as HTMLElement).dataset.frame),
    );

test("home: the dish changes angle with the scroll @layout", async ({ page }, info) => {
  test.setTimeout(45_000);
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await fits(page);
  // Timeline positions where each view is at rest.
  for (const [index, [view, at]] of (
    [
      ["front", 0],
      ["side", 0.32],
      ["top", 0.65],
      ["close", 1],
    ] as const
  ).entries()) {
    await page.evaluate((part) => {
      const section = document.querySelector("section")!;
      scrollTo({ top: part * (section.offsetHeight - innerHeight), behavior: "instant" });
    }, at);
    await expect.poll(() => visibleFrame(page)).toEqual([view]);
    await expect
      .poll(() =>
        page
          .locator("[data-caption]")
          .nth(index)
          .evaluate((c) => Number(getComputedStyle(c).opacity)),
      )
      .toBeGreaterThan(0.95);
    await page.waitForTimeout(500);
    await shot(page, info, `home-${index + 1}-${view}`);
  }
  for (const [name, heading] of [
    ["steps", "From craving to doorstep"],
    ["taste", "Masala Dosa"],
    ["ask", /Plain words in/],
    ["rules", "One yes, one order"],
    ["mcp", "Bring your own AI"],
    ["end", /Telugu/],
  ] as const) {
    await page
      .getByRole("heading", { name: heading })
      .evaluate((h) => h.scrollIntoView({ block: "center", behavior: "instant" }));
    await page.waitForTimeout(1100);
    await shot(page, info, `home-${name}`);
  }
});

test("home: reduced motion shows still pictures @layout", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await fits(page);
  const height = await page
    .locator("section")
    .first()
    .evaluate((s) => (s as HTMLElement).offsetHeight / innerHeight);
  expect(height).toBeLessThan(1.6);
  await expect(page.getByRole("heading", { name: "Checked three times over" })).toBeVisible();
  expect(await page.locator("section [data-frame='side']").isVisible()).toBe(false);
});

test("accounts, menu, orders and profile fit @layout", async ({ page }, info) => {
  await page.goto("/signup");
  await expect(page.getByRole("button", { name: "Create account" })).toBeVisible();
  await fits(page);
  await shot(page, info, "signup");
  await page.goto("/login");
  await fits(page);
  await shot(page, info, "login");
  await signedIn(page, { budget: 900, allergens: ["peanuts"] });
  await page.goto("/menu");
  await expect(page.getByTestId("restaurant").first()).toBeVisible();
  await fits(page);
  await shot(page, info, "menu");
  await page.getByRole("button", { name: /^Add / }).first().click();
  await expect(page.getByTestId("toaster")).toContainText("is in your cart");
  await fits(page);
  await shot(page, info, "menu-added");
  await page.goto("/profile");
  await expect(page.getByRole("button", { name: "Save changes" })).toBeVisible();
  await fits(page);
  await shot(page, info, "profile");
});

test("chat, review and tracking fit @layout", async ({ page }, info) => {
  test.setTimeout(45_000);
  await signedIn(page, { budget: 900, allergens: ["peanuts"] });
  await page.goto("/genie");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await fits(page);
  await expect(page.getByTestId("meal-pick").first()).toBeVisible();
  await shot(page, info, "genie-1-welcome");
  await say(page, "Show me some biryani");
  await shot(page, info, "genie-2-results");
  await say(page, "Order 4 of biryani");
  await expect(page.getByTestId("review")).toHaveCount(1);
  await page.waitForTimeout(400);
  await shot(page, info, "genie-3-review");
  await page.getByTestId("confirm-order").click();
  await expect(page.getByTestId("review")).toHaveAttribute("data-stage", "second");
  await page.waitForTimeout(1200);
  await shot(page, info, "genie-4-second-yes");
  await page.getByTestId("confirm-order").click();
  await expect(page.getByTestId("tracker")).toBeVisible();
  await fits(page);
  await shot(page, info, "genie-5-tracking");
  await page.goto("/orders");
  await expect(page.getByTestId("tracker")).toBeVisible();
  await fits(page);
  await shot(page, info, "orders");
});
