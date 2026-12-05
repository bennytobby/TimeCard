import { defineConfig, devices } from "@playwright/test";

const port = Number(process.env.PORT || 4317);
// BASE_URL=https://timecard-cli.vercel.app runs the same test against production.
const live = process.env.BASE_URL;

export default defineConfig({
  testDir: "tests",
  timeout: 240_000,
  expect: { timeout: 90_000 },
  outputDir: "test-results/artifacts",
  use: { baseURL: live || `http://127.0.0.1:${port}` },
  projects: [
    // Each project runs only the test whose title starts with "<name>:".
    { name: "desktop", grep: /desktop:/, use: { ...devices["Desktop Chrome"], viewport: { width: 1280, height: 900 } } },
    { name: "phone", grep: /phone:/, use: { ...devices["Pixel 7"], viewport: { width: 390, height: 844 } } },
  ],
  webServer: live
    ? undefined
    : {
        command: "node build.mjs && node serve.mjs",
        url: `http://127.0.0.1:${port}`,
        reuseExistingServer: !process.env.CI,
        env: { PORT: String(port) },
      },
});
