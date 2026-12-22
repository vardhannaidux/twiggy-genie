import { expect, say, signedIn, test } from "./helpers";

const PEANUT_DISH = "D0010";

test("an allergy told only in chat blocks the cart panel too @layout", async ({ page }) => {
  const { call } = await signedIn(page, { city: "Bengaluru" });
  await call("POST", "/api/cart/items", { dish_id: PEANUT_DISH });
  await page.goto("/genie");
  const review = page.getByTestId("review-order");
  // On a phone the cart is a sheet.
  const small = page.getByRole("button", { name: /View cart/ });
  await expect(review.or(small).first()).toBeVisible();
  const phone = await small.isVisible();

  if (phone) await small.click();
  await review.click();
  await expect(page.getByTestId("review")).toBeVisible();
  if (phone) await page.keyboard.press("Escape");

  await say(page, "Wait, I am allergic to peanuts");
  await expect(page.getByTestId("genie-message").last()).toContainText("Save it in your profile");
  if (phone) await small.click();
  await expect(page.getByTestId("review"), "the open review is closed").toBeHidden();
  await expect(page.getByTestId("cart")).toContainText("contains peanut");
  await expect(review).toBeDisabled();
  expect(await call("GET", "/api/orders")).toEqual([]);
});
