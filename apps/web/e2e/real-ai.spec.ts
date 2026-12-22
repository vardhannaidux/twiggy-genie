import { expect, signedIn, say, test } from "./helpers";

// Uses real AI quota, so it runs only on request: see README, "Testing with the real AI".
test.skip(!process.env.REAL_AI, "set REAL_AI=1 and start the backend with USE_REAL_AI=1");

test("a real conversation ends in one confirmed order", async ({ page }) => {
  test.setTimeout(100_000);
  const { call } = await signedIn(page, { allergens: ["peanuts"], budget: 800 });
  await page.goto("/genie");
  await say(page, "I want a spicy chicken biryani under 400 rupees, please order one");
  console.log(await page.getByTestId("genie-message").last().innerText());
  await expect(page.getByTestId("tool-call").first()).toBeVisible();
  if (!(await page.getByTestId("review").count())) {
    await say(page, "Yes, the first one is good. Add one and show me the order.");
    console.log(await page.getByTestId("genie-message").last().innerText());
  }
  await expect(page.getByTestId("review")).toBeVisible();
  expect(await call("GET", "/api/orders")).toHaveLength(0);
  await page.getByTestId("confirm-order").click();
  await expect(page.getByTestId("tracker")).toBeVisible();
  const orders = await call("GET", "/api/orders");
  expect(orders).toHaveLength(1);
  expect(orders[0].total).toBeLessThanOrEqual(400);
  await say(page, "Where is my order?");
  await expect(page.locator("[data-tool=track_order]")).toHaveAttribute("data-state", "ok");
  console.log(await page.getByTestId("genie-message").last().innerText());
  if (process.env.SCREENSHOTS)
    await page.screenshot({ path: "screenshots/genie-real-ai-desktop.jpg", type: "jpeg", quality: 82 });
});
