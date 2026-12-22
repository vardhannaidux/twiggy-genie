import { expect, signedIn, say, test } from "./helpers";

const sse = (events: [string, unknown][]) =>
  events.map(([event, data]) => `event: ${event}\ndata: ${JSON.stringify(data)}\n\n`).join("");

test("text from restaurants and the AI is never treated as HTML", async ({ page }) => {
  await signedIn(page);
  const attack = `<img src=x onerror="window.hacked=1"><script>window.hacked=1</script>`;
  const id = crypto.randomUUID();
  await page.route("**/agent/chat", (route) =>
    route.fulfill({
      contentType: "text/event-stream",
      headers: { "Access-Control-Allow-Origin": "*" },
      body: sse([
        ["conversation", { id }],
        ["tool_start", { id: "1", name: "search_restaurants", arguments: { query: attack } }],
        [
          "tool_end",
          {
            id: "1",
            name: "search_restaurants",
            ok: true,
            blocked_by_genie: false,
            duration_ms: 1,
            result: { restaurants: [{ id: "R1", name: attack, dishes: [{ id: "D1", name: attack, price: 1 }] }] },
          },
        ],
        ["text", { text: `**${attack}**\n- ${attack}` }],
        ["done", { tool_calls: 1, usage: [] }],
      ]),
    }),
  );
  await page.goto("/genie");
  await say(page, "hello");
  await expect(page.getByTestId("restaurant").getByRole("heading").first()).toHaveText(attack);
  expect(await page.evaluate(() => "hacked" in window)).toBe(false);
  expect(await page.getByTestId("genie-message").locator("img, script").count()).toBe(0);
});

test("a restarted answer replaces the first one", async ({ page }) => {
  await signedIn(page);
  await page.route("**/agent/chat", (route) =>
    route.fulfill({
      contentType: "text/event-stream",
      headers: { "Access-Control-Allow-Origin": "*" },
      body: sse([
        ["conversation", { id: crypto.randomUUID() }],
        ["text", { text: "Half an ans" }],
        ["text_reset", {}],
        ["text", { text: "Full answer." }],
        ["done", { tool_calls: 0, usage: [] }],
      ]),
    }),
  );
  await page.goto("/genie");
  await say(page, "hello");
  await expect(page.getByTestId("genie-message")).toHaveText("Full answer.");
});

test("a server failure is explained and the chat still works", async ({ page }) => {
  await signedIn(page);
  await page.goto("/genie");
  await say(page, "break please");
  await expect(page.getByTestId("genie-message").getByRole("alert")).toContainText("Something went wrong on our side");
  await say(page, "hello");
  await expect(page.getByTestId("genie-message").last()).toContainText("What are you in the mood for?");
});

test.describe("accounts", () => {
  test.use({ allow: /(HTTP|status of) 40[19]/ });

  test("wrong password, login, logout and a revoked token", async ({ page }) => {
    const account = { email: `e2e-${crypto.randomUUID()}@example.com`, password: crypto.randomUUID() };
    await page.request.post("http://127.0.0.1:8010/api/auth/signup", {
      data: { ...account, diet: "veg", city: "Pune" },
    });
    await page.goto("/login?next=//evil.example/steal");
    await page.getByLabel("Email").fill(account.email);
    await page.getByLabel("Password", { exact: true }).fill("not the password");
    await page.getByRole("button", { name: "Log in" }).click();
    await expect(page.locator("form").getByRole("alert")).toBeVisible();
    await page.getByLabel("Password", { exact: true }).fill(account.password);
    await page.getByRole("button", { name: "Log in" }).click();
    // The crafted link does not leave the site.
    await expect(page).toHaveURL(/localhost:\d+\/genie$/);

    await page.getByRole("link", { name: "Profile" }).click();
    await page.getByText("Jain", { exact: true }).click();
    await page.getByLabel(/Budget/).fill("450");
    await page.getByRole("button", { name: "Save changes" }).click();
    await expect(page.getByText("Saved", { exact: true })).toBeVisible();
    await page.reload();
    await expect(page.getByRole("radio", { name: /Jain/ })).toBeChecked();
    await expect(page.getByLabel(/Budget/)).toHaveValue("450");

    const token = await page.evaluate(() => localStorage.getItem("twiggy.token"));
    await page.getByRole("button", { name: "Log out" }).click();
    await expect(page).toHaveURL(/\/login/);
    await page.evaluate((old) => localStorage.setItem("twiggy.token", old!), token);
    await page.goto("/orders");
    await expect(page).toHaveURL(/\/login\?next=%2Forders/);
  });
});
