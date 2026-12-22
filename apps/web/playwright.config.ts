import { defineConfig, devices } from "@playwright/test";

// Every test opens a new, empty browser context, which is what an incognito window is.
export default defineConfig({
  testDir: "e2e",
  fullyParallel: true,
  workers: 6,
  timeout: 25_000,
  expect: { timeout: 7_000 },
  reporter: [["list"]],
  use: {
    baseURL: process.env.WEB_URL ?? "http://localhost:3011",
    channel: "chrome",
    trace: "retain-on-failure",
  },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"], viewport: { width: 1440, height: 900 } } },
    { name: "tablet", use: { viewport: { width: 820, height: 1180 }, hasTouch: true }, grep: /@layout/ },
    { name: "mobile", use: { ...devices["Pixel 7"], channel: "chrome" }, grep: /@layout/ },
  ],
  webServer: [
    {
      command: "uv run python apps/web/e2e/backend.py",
      cwd: "../..",
      url: "http://127.0.0.1:8010/healthz",
      timeout: 60_000,
      reuseExistingServer: true,
    },
    {
      // Build first: npm run build:e2e
      command: "npx next start --port 3011",
      url: "http://localhost:3011/login",
      timeout: 60_000,
      reuseExistingServer: true,
    },
  ],
});
