import { expect, signedIn, say, test } from "./helpers";

test("a new person signs up, chats, confirms and tracks an order", async ({ page }) => {
  test.setTimeout(45_000);
  await page.goto("/genie");
  await expect(page).toHaveURL(/\/login\?next=%2Fgenie/);
  await page.getByRole("link", { name: "Create an account" }).click();
  await expect(page.getByRole("heading", { name: "Tell Genie how you eat" })).toBeVisible();
  await page.getByLabel("Email").fill(`e2e-${crypto.randomUUID()}@example.com`);
  await page.getByLabel("Password", { exact: true }).fill(crypto.randomUUID());
  await page.getByText("Everything", { exact: true }).click();
  await page.getByText("Peanut", { exact: true }).click();
  await page.getByLabel("City").selectOption("Hyderabad");
  await page.getByLabel(/Delivery address/).fill("Flat 4, Lake View Road");
  await page.getByLabel(/Budget/).fill("1500");
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page).toHaveURL(/\/genie$/);
  await expect(page.getByText(/avoid peanut/)).toBeVisible();

  await say(page, "Order 2 of biryani");
  const tools = page.getByTestId("tool-call");
  await expect(tools).toHaveCount(3);
  for (const [index, name] of ["search_restaurants", "add_to_cart", "preview_order"].entries()) {
    await expect(tools.nth(index)).toHaveAttribute("data-tool", name);
    await expect(tools.nth(index)).toHaveAttribute("data-state", "ok");
  }
  await expect(page.getByTestId("restaurant").first()).toBeVisible();
  // Nothing is ordered before the yes.
  await expect(page.getByTestId("review")).toHaveAttribute("data-stage", "first");
  await expect(page.getByTestId("tracker")).toHaveCount(0);
  await expect(page.getByTestId("review")).toContainText("Flat 4, Lake View Road, Hyderabad");

  await page.getByTestId("confirm-order").click();
  await expect(page.getByTestId("tracker")).toHaveAttribute("data-status", "PLACED");
  // The status changes by itself in both places, without asking for it.
  const inChat = page.getByTestId("genie-message").getByTestId("order-card");
  await expect(inChat).toHaveAttribute("data-status", "PLACED");
  await expect(page.getByTestId("tracker")).toHaveAttribute("data-status", "ACCEPTED", { timeout: 25_000 });
  await expect(inChat).toHaveAttribute("data-status", "ACCEPTED");
  await page.getByRole("link", { name: "Orders" }).click();
  await expect(page.getByTestId("tracker")).toHaveAttribute("data-status", "ACCEPTED");
});

test("shows tool arguments and results, and restores the chat after a refresh", async ({ page }) => {
  await signedIn(page);
  await page.goto("/genie");
  await say(page, "Order some biryani");
  const search = page.getByTestId("tool-call").first();
  await search.getByRole("button", { expanded: false }).first().click();
  await expect(search.getByText('"query": "biryani"')).toBeVisible();
  const total = await page.getByTestId("review-total").textContent();
  await page.reload();
  await expect(page.getByTestId("user-message")).toHaveText("Order some biryani");
  await expect(page.getByTestId("review-total")).toHaveText(total!);
  await page.getByTestId("confirm-order").click();
  await expect(page.getByTestId("tracker")).toBeVisible();
});

test("orders without the AI: search, menu, quantity, review, confirm, cancel", async ({ page }) => {
  const { call } = await signedIn(page);
  await page.goto("/menu");
  await page.getByLabel("Dish, cuisine or restaurant").fill("biryani");
  await page.getByRole("button", { name: "Search" }).click();
  await expect(page.getByRole("status")).toContainText(/\d+ restaurant/);
  await page.getByTestId("restaurant").first().getByRole("button", { name: "Full menu" }).click();
  const dialog = page.getByRole("dialog");
  const dish = dialog.getByTestId("dish").first();
  await dish.getByRole("button", { name: /^Add / }).click();
  await dish.getByRole("button", { name: /^One more / }).click();
  await expect(dish.getByRole("group")).toContainText("2");
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("cart")).toHaveAttribute("data-count", "2");
  const cart = await call("GET", "/api/cart");
  await expect(page.getByTestId("cart-total")).toHaveText(`₹${cart.total.toLocaleString("en-IN")}`);

  await page.getByTestId("review-order").click();
  await page.getByTestId("confirm-order").click();
  await expect(page.getByTestId("tracker")).toHaveAttribute("data-status", "PLACED");
  await page.getByRole("button", { name: "Cancel order" }).click();
  await page.getByRole("button", { name: "Yes, cancel it" }).click();
  await expect(page.getByTestId("tracker")).toHaveAttribute("data-status", "CANCELLED");
  expect((await call("GET", "/api/orders"))[0].status).toBe("CANCELLED");
});

for (const [why, taste, quantity] of [
  ["above ₹2,000", {}, 20],
  ["over the user's budget", { budget: 100 }, 1],
] as const) {
  test(`asks twice when an order is ${why}`, async ({ page }) => {
    const { call } = await signedIn(page, taste);
    await page.goto("/genie");
    await say(page, `Order ${quantity} of biryani`);
    // Two fast clicks count as one yes.
    await page.getByTestId("confirm-order").dblclick();
    await expect(page.getByTestId("review")).toHaveAttribute("data-stage", "second");
    expect(await call("GET", "/api/orders")).toHaveLength(0);
    await page.getByTestId("confirm-order").click();
    await expect(page.getByTestId("tracker")).toBeVisible();
    expect(await call("GET", "/api/orders")).toHaveLength(1);
  });
}

test("asks twice from the cart too", async ({ page }) => {
  const { call } = await signedIn(page, { budget: 50 });
  const found = await call("GET", "/api/restaurants?query=biryani");
  await call("POST", "/api/cart/items", { dish_id: found.restaurants[0].matching_dishes[0].id });
  await page.goto("/menu");
  await page.getByTestId("review-order").click();
  await page.getByTestId("confirm-order").dblclick();
  await expect(page.getByTestId("review")).toHaveAttribute("data-stage", "second");
  expect(await call("GET", "/api/orders")).toHaveLength(0);
  await page.getByTestId("confirm-order").click();
  await expect(page.getByTestId("tracker")).toBeVisible();
  expect(await call("GET", "/api/orders")).toHaveLength(1);
});

test("a changed cart cancels the review", async ({ page }) => {
  const { call } = await signedIn(page);
  await page.goto("/genie");
  await say(page, "Order some biryani");
  // The cart changes elsewhere, such as in another tab or AI app.
  const cart = await call("GET", "/api/cart");
  await call("POST", "/api/cart/items", { dish_id: cart.items[0].dish_id, quantity: 3, mode: "set" });
  await page.getByTestId("confirm-order").click();
  await expect(page.getByText(/out of date/)).toBeVisible();
  await expect(page.getByTestId("review-total")).toHaveText(
    `₹${(cart.items[0].unit_price * 3).toLocaleString("en-IN")}`,
  );
  expect(await call("GET", "/api/orders")).toHaveLength(0);
});

test.describe("lost answer", () => {
  test.use({ allow: /ERR_FAILED|HTTP 409|status of 409/ });
  test("a dropped connection while ordering cannot order twice", async ({ page }) => {
    const { call } = await signedIn(page);
    const found = await call("GET", "/api/restaurants?query=biryani");
    await call("POST", "/api/cart/items", { dish_id: found.restaurants[0].matching_dishes[0].id });
    await page.goto("/menu");
    await page.getByTestId("review-order").click();
    let drop = true;
    await page.route("**/api/orders", async (route) => {
      if (route.request().method() !== "POST" || !drop) return route.fallback();
      drop = false;
      await route.fetch(); // The server places the order, but its answer is lost.
      await route.abort();
    });
    await page.getByTestId("confirm-order").click();
    await expect(page.getByText(/don't know if the order went through/).first()).toBeVisible();
    await page.getByTestId("confirm-order").click();
    await expect(page.getByTestId("tracker")).toBeVisible();
    expect(await call("GET", "/api/orders")).toHaveLength(1);
  });
});

test("keeps unsafe dishes out and explains why", async ({ page }) => {
  await signedIn(page, { diet: "jain", allergens: ["dairy"] });
  await page.goto("/menu");
  await expect(page.getByText(/dishes left out/)).toBeVisible();
  await page.getByTestId("restaurant").first().getByRole("button", { name: "Full menu" }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByRole("heading", { name: "Not for you" })).toBeVisible();
  const refused = dialog.getByTestId("dish").filter({ hasText: "Not for you:" });
  expect(await refused.count()).toBeGreaterThan(0);
  await expect(refused.getByRole("button", { name: /^Add / })).toHaveCount(0);
});

test.describe("one restaurant per cart", () => {
  test.use({ allow: /HTTP 409|status of 409/ });
  test("asks before replacing the cart", async ({ page }) => {
    const { call } = await signedIn(page);
    await page.goto("/menu");
    const cards = page.getByTestId("restaurant");
    await cards.nth(0).getByRole("button", { name: /^Add / }).first().click();
    await expect(page.getByTestId("cart")).toHaveAttribute("data-count", "1");
    const before = await call("GET", "/api/cart");
    await cards.nth(1).getByRole("button", { name: /^Add / }).first().click();
    await page.getByRole("button", { name: "Keep my cart" }).click();
    expect((await call("GET", "/api/cart")).restaurant.id).toBe(before.restaurant.id);
    await cards.nth(1).getByRole("button", { name: /^Add / }).first().click();
    await page.getByRole("button", { name: "Replace cart" }).click();
    await expect(page.getByTestId("cart")).not.toContainText(before.restaurant.name);
    expect((await call("GET", "/api/cart")).restaurant.id).not.toBe(before.restaurant.id);
  });
});
