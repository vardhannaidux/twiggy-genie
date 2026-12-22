import { expect, test as base, type Page } from "@playwright/test";

export const API = process.env.API_URL ?? "http://127.0.0.1:8010";

/** Fails any test whose page logs an error, throws, or gets an unexpected failed response. */
export const test = base.extend<{ allow: RegExp }>({
  allow: [/^$/, { option: true }],
  page: async ({ page, allow }, run) => {
    const problems: string[] = [];
    const note = (text: string) => {
      if (!allow.test(text)) problems.push(text);
    };
    page.on(
      "console",
      (message) => message.type() === "error" && note(`console: ${message.text()} ${message.location().url}`),
    );
    page.on("pageerror", (error) => note(`exception: ${error.message}`));
    page.on("response", (r) => r.status() >= 400 && note(`HTTP ${r.status()} ${r.url()}`));
    await run(page);
    expect(problems).toEqual([]);
  },
});
export { expect };

export type Taste = { diet?: string; allergens?: string[]; city?: string; budget?: number };

/** Signs in with a fresh account made through the public evaluation endpoint. */
export async function signedIn(page: Page, taste: Taste = {}) {
  const response = await page.request.post(`${API}/api/eval/token`, {
    data: { diet: "nonveg", allergens: [], city: "Hyderabad", ...taste },
  });
  expect(response.ok()).toBeTruthy();
  const { token } = await response.json();
  await page.addInitScript((value) => {
    if (!sessionStorage.getItem("seeded")) {
      localStorage.setItem("twiggy.token", value);
      sessionStorage.setItem("seeded", "1");
    }
  }, token);
  const call = async (method: string, path: string, data?: unknown) => {
    const r = await page.request.fetch(API + path, { method, data, headers: { Authorization: `Bearer ${token}` } });
    return r.json();
  };
  return { token, call };
}

export async function say(page: Page, text: string) {
  await page.getByLabel("Message Genie").fill(text);
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByTestId("genie-message").last()).toHaveAttribute("data-done", "true", { timeout: 20_000 });
}
