import type { Page } from "@playwright/test";

import { expect, say, signedIn, test } from "./helpers";

const place = async (page: Page) => {
  await page.goto("/genie");
  await say(page, "Order some biryani");
  await page.getByTestId("confirm-order").click();
  await expect(page.getByTestId("tracker")).toBeVisible();
};

test("one stream follows an order, wherever it is shown", async ({ page }) => {
  const { call } = await signedIn(page);
  const asked: string[] = [];
  page.on("request", (r) => /\/api\/orders\/ord_/.test(r.url()) && asked.push(r.url()));
  await place(page);
  const card = page.getByTestId("order-card");
  await expect(card).toHaveAttribute("data-status", "PLACED");
  await expect.poll(() => asked.length).toBe(1);
  expect(asked[0]).toMatch(/\/events$/);
  // Cancelled somewhere else, such as another tab or AI app.
  const [order] = await call("GET", "/api/orders");
  await call("POST", `/api/orders/${order.id}/cancel`);
  await expect(card).toHaveAttribute("data-status", "CANCELLED", { timeout: 10_000 });
  await expect(page.getByTestId("tracker")).toHaveAttribute("data-status", "CANCELLED");
  expect(asked).toHaveLength(1);
});

test("the order card comes back after a refresh", async ({ page }) => {
  await signedIn(page);
  await place(page);
  await page.reload();
  await expect(page.getByTestId("order-card")).toBeVisible();
});

test.describe("without the stream", () => {
  test.use({ allow: /(HTTP|status of) 404/ });
  test("tracking falls back to asking", async ({ page }) => {
    const { call } = await signedIn(page);
    await page.route("**/api/orders/*/events", (route) =>
      route.fulfill({
        status: 404,
        headers: { "Access-Control-Allow-Origin": "*" },
        json: { error: { code: "NOT_FOUND", message: "Not found", details: {} } },
      }),
    );
    await place(page);
    const [order] = await call("GET", "/api/orders");
    await call("POST", `/api/orders/${order.id}/cancel`);
    await expect(page.getByTestId("order-card")).toHaveAttribute("data-status", "CANCELLED", { timeout: 10_000 });
  });
});

test("My usual appears after an order and is sent to Genie", async ({ page }) => {
  await signedIn(page);
  await page.goto("/genie");
  await expect(page.getByRole("button", { name: "Something sweet" })).toBeVisible();
  await expect(page.getByRole("button", { name: /My usual/ })).toHaveCount(0);
  await place(page);
  await page.getByRole("button", { name: "New chat" }).click();
  await page.getByRole("button", { name: /My usual: .*Biryani/ }).click();
  await expect(page.getByTestId("user-message")).toHaveText("My usual");
});

test("the address can be changed and removed in the profile", async ({ page }) => {
  const { call } = await signedIn(page);
  await page.goto("/profile");
  const address = page.getByLabel(/Delivery address/);
  for (const [typed, kept] of [
    ["12 Tank Bund Road", "12 Tank Bund Road"],
    ["", null],
  ] as const) {
    await address.fill(typed);
    await page.getByRole("button", { name: "Save changes" }).click();
    await expect(page.getByText("Saved", { exact: true })).toBeVisible();
    expect((await call("GET", "/api/me")).profile.address).toBe(kept);
  }
});

for (const [time, heading, dish] of [
  ["2026-12-23T03:00:00Z", "Good for breakfast in Hyderabad", /^Idli Sambar/],
  ["2026-12-23T15:00:00Z", "Good for dinner in Hyderabad", /^Hyderabadi Chicken Biryani/],
  ["2026-12-23T20:00:00Z", "Good for a late bite in Hyderabad", /^Veg Dum Biryani|^Millet Khichdi/],
] as const) {
  test(`suggestions fit the time of day: ${heading}`, async ({ page }) => {
    await page.clock.setFixedTime(new Date(time));
    await signedIn(page);
    await page.goto("/genie");
    await expect(page.getByRole("heading", { name: heading })).toBeVisible();
    await expect(page.getByTestId("meal-pick").first()).toHaveText(dish);
    await page.getByTestId("meal-pick").first().click();
    await expect(page.getByTestId("user-message")).toHaveText(/ from /);
  });
}

test("time of day suggestions respect allergies and diet", async ({ page }) => {
  await page.clock.setFixedTime(new Date("2026-12-23T15:00:00Z"));
  await signedIn(page, { diet: "veg", allergens: ["dairy"] });
  await page.goto("/genie");
  // Dal, thali and paneer contain dairy, and the biryani has chicken.
  await expect(page.getByTestId("meal-pick")).toHaveText([/^Millet Khichdi/]);
});

test("a sleeping server is explained until it wakes", async ({ page }) => {
  let wake = () => {};
  const asleep = new Promise<void>((resolve) => (wake = resolve));
  await page.route("**/healthz", async (route) => {
    await asleep;
    await route.continue();
  });
  await page.goto("/login");
  await expect(page.getByText(/Waking up the kitchen/)).toBeVisible();
  wake();
  await expect(page.getByText(/Waking up the kitchen/)).toHaveCount(0);
});

test.describe("when the server does not answer", () => {
  test.use({ allow: /502|ERR_FAILED/ });

  test("a sleeping server that answers 502 is asked again until it wakes", async ({ page }) => {
    await signedIn(page);
    let awake = false;
    await page.route(/\/(healthz|api\/|agent\/)/, (route) =>
      awake ? route.continue() : route.fulfill({ status: 502, body: "502" }),
    );
    await page.goto("/orders");
    await expect(page.getByText(/Waking up the kitchen/)).toBeVisible();
    await expect(page.getByRole("button", { name: "Try again" })).toHaveCount(0);
    const loaded = page.waitForResponse((r) => r.url().endsWith("/api/orders") && r.ok());
    awake = true;
    await loaded;
    await expect(page.getByText(/Waking up the kitchen/)).toHaveCount(0);
  });

  test("a yes to an order is never sent twice", async ({ page }) => {
    await signedIn(page);
    await page.goto("/genie");
    await say(page, "Order some biryani");
    let sent = 0;
    await page.route(/\/agent\/confirm/, (route) => {
      sent++;
      return route.abort();
    });
    await page.getByTestId("confirm-order").click();
    await expect.poll(() => sent).toBe(1);
    await page.waitForTimeout(3_000);
    expect(sent).toBe(1);
  });
});

test.describe("voice", () => {
  /** A stand-in for the browser's speech engine. A real one needs a microphone and a person. */
  const fakeSpeech = (page: Page, outcome: { hears?: string; fails?: string }) =>
    page.addInitScript(({ hears, fails }) => {
      const spoken: string[] = [];
      class Engine {
        lang = "";
        onresult?: (event: object) => void;
        onerror?: (event: object) => void;
        onend?: () => void;
        start() {
          Object.assign(window, { heardIn: this.lang });
          setTimeout(() => {
            if (fails) this.onerror?.({ error: fails });
            else this.onresult?.({ results: [[{ transcript: hears }]] });
            setTimeout(() => this.onend?.(), 200);
          }, 200);
        }
        stop() {}
        abort() {}
      }
      Object.assign(window, { SpeechRecognition: Engine, webkitSpeechRecognition: Engine, spoken });
      speechSynthesis.speak = (speech) => void spoken.push(speech.text);
    }, outcome);

  test("speech fills the box but is never sent by itself", async ({ page }) => {
    await fakeSpeech(page, { hears: "biryani no peanuts" });
    await signedIn(page);
    await page.goto("/genie");
    await page.getByRole("button", { name: /Speaking language/ }).click();
    await page.getByLabel("Message Genie").fill("Spicy");
    await page.getByRole("button", { name: "Speak", exact: true }).click();
    await expect(page.getByRole("button", { name: "Stop listening" })).toBeVisible();
    await expect(page.getByLabel("Message Genie")).toHaveValue("Spicy biryani no peanuts");
    await expect(page.getByRole("button", { name: "Speak", exact: true })).toBeVisible();
    await expect(page.getByTestId("user-message")).toHaveCount(0);
    expect(await page.evaluate(() => (window as unknown as { heardIn: string }).heardIn)).toBe("hi-IN");
  });

  test("replies are read aloud only when asked for", async ({ page }) => {
    await fakeSpeech(page, { hears: "" });
    await signedIn(page);
    await page.goto("/genie");
    const spoken = () => page.evaluate(() => (window as unknown as { spoken: string[] }).spoken);
    await say(page, "hello");
    expect(await spoken()).toEqual([]);
    await page.getByRole("button", { name: "Read replies aloud" }).click();
    await say(page, "hello");
    await expect.poll(spoken).toEqual([expect.stringContaining("What are you in the mood for?")]);
  });

  test("a blocked microphone is explained", async ({ page }) => {
    await fakeSpeech(page, { fails: "not-allowed" });
    await signedIn(page);
    await page.goto("/genie");
    await page.getByRole("button", { name: "Speak", exact: true }).click();
    await expect(page.getByText(/blocking the microphone/)).toBeVisible();
  });

  test("there is no microphone button where the browser cannot listen", async ({ page }) => {
    await page.addInitScript(() =>
      Object.assign(window, { SpeechRecognition: undefined, webkitSpeechRecognition: undefined }),
    );
    await signedIn(page);
    await page.goto("/genie");
    await expect(page.getByRole("button", { name: "Send" })).toBeVisible();
    await expect(page.getByRole("button", { name: "Speak", exact: true })).toHaveCount(0);
  });
});
