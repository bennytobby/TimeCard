// Drives the sandbox the way a visitor does: real Pyodide from the CDN,
// real timecard code, the page's own Content-Security-Policy.
import { expect, test } from "@playwright/test";

const shots = "test-results/verify";

function watchForProblems(page) {
  const problems = [];
  page.on("console", (msg) => {
    if (msg.type() === "error" || /Content.Security.Policy/i.test(msg.text())) problems.push(msg.text());
  });
  page.on("pageerror", (err) => problems.push(String(err)));
  return problems;
}

const screen = (page) => page.locator("#terminal .xterm-rows");

async function ready(page) {
  await page.goto("/");
  await expect(screen(page)).toContainText("Ready.", { timeout: 120_000 });
}

async function type(page, text) {
  await page.locator("#terminal .xterm-helper-textarea").focus();
  await page.keyboard.type(text);
  await page.keyboard.press("Enter");
}

test("desktop: commands, dashboard and chart", async ({ page }) => {
  const problems = watchForProblems(page);
  await ready(page);

  await page.getByRole("button", { name: "demo", exact: true }).click();
  await expect(screen(page)).toContainText("Loaded a sample week");

  await type(page, 'timecard start "Playwright run"');
  await expect(screen(page)).toContainText("Started tracking 'Playwright run'");

  await page.getByRole("button", { name: "timecard summary" }).click();
  await expect(screen(page)).toContainText("Time summary: today");
  await expect(screen(page)).toContainText("Deep work: thesis");
  // Yesterday's "Reading" session only shows up over a wider range.
  await expect(screen(page)).not.toContainText("Reading");
  await type(page, "timecard summary --week");
  await expect(screen(page)).toContainText("Time summary: last 7 days");
  await expect(screen(page)).toContainText("Reading");
  await type(page, "clear");

  // The real Textual dashboard, drawn into the terminal.
  await page.getByRole("button", { name: "timecard", exact: true }).click();
  await expect(screen(page)).toContainText("TRACKING");
  await expect(screen(page)).toContainText("Last 7 days");
  await page.screenshot({ path: `${shots}/desktop-dashboard.png`, fullPage: true });
  // Link preview: copy to src/og.png when the page changes.
  await page.locator(".window").screenshot({ path: `${shots}/og.png` });

  await page.locator("#terminal .xterm-helper-textarea").focus();
  await page.keyboard.press("p");
  await expect(screen(page)).toContainText("PAUSED");
  await page.keyboard.press("q");
  await expect(screen(page)).toContainText("Left the dashboard");

  await type(page, "timecard status");
  await expect(screen(page)).toContainText("Paused task: Playwright run");

  // Data survives a reload.
  await page.reload();
  await expect(screen(page)).toContainText("Ready.", { timeout: 120_000 });
  await type(page, "timecard status");
  await expect(screen(page)).toContainText("Paused task: Playwright run");

  await type(page, "timecard visualize --week");
  const chart = page.getByRole("img", { name: /Bar chart of minutes/ });
  await expect(chart).toBeVisible({ timeout: 180_000 });
  expect(await chart.evaluate((img) => img.naturalWidth)).toBeGreaterThan(500);
  await page.screenshot({ path: `${shots}/desktop-chart.png`, fullPage: true });

  expect(problems).toEqual([]);
});

test("desktop: demo keeps saved sessions", async ({ page }) => {
  const problems = watchForProblems(page);
  await ready(page);

  await type(page, 'timecard start "My own task"');
  await expect(screen(page)).toContainText("Started tracking 'My own task'");
  await type(page, "timecard stop");
  await expect(screen(page)).toContainText("Stopped tracking 'My own task'");
  await type(page, "demo");
  await expect(screen(page)).toContainText("next to your 1 saved");

  await page.reload();
  await expect(screen(page)).toContainText("Ready.", { timeout: 120_000 });
  await type(page, "timecard summary --all");
  await expect(screen(page)).toContainText("Time summary: all time");
  await expect(screen(page)).toContainText("My own task");
  await expect(screen(page)).toContainText("Deep work: thesis");

  // Running it again doesn't double the sample week.
  await type(page, "demo");
  await expect(screen(page)).toContainText("already loaded");

  expect(problems).toEqual([]);
});

test("desktop: an empty chart request clears the old chart", async ({ page }) => {
  const problems = watchForProblems(page);
  await ready(page);

  await type(page, "demo");
  await expect(screen(page)).toContainText("Loaded a sample week");
  await type(page, "timecard visualize --all");
  const chart = page.getByRole("img", { name: /Bar chart of minutes/ });
  await expect(chart).toBeVisible({ timeout: 180_000 });

  await type(page, "timecard reset");
  await expect(screen(page)).toContainText("All logs and paused task have been cleared");
  await type(page, "timecard visualize");
  await expect(screen(page)).toContainText("Nothing to chart for today");
  await expect(chart).toBeHidden();

  expect(problems).toEqual([]);
});

test("phone: commands work and the dashboard explains itself", async ({ page }) => {
  const problems = watchForProblems(page);
  await ready(page);

  await expect(page.getByText("The live dashboard needs a wider window")).toBeVisible();
  await page.getByRole("button", { name: "demo", exact: true }).click();
  await expect(screen(page)).toContainText("Loaded a sample week");
  await page.getByRole("button", { name: 'timecard start "Write blog post"' }).click();
  await expect(screen(page)).toContainText("Started tracking");
  await page.getByRole("button", { name: "timecard", exact: true }).click();
  await expect(screen(page)).toContainText("The dashboard needs at least");

  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow).toBeLessThanOrEqual(0);
  await page.screenshot({ path: `${shots}/phone.png`, fullPage: true });

  expect(problems).toEqual([]);
});

test("desktop: only Param's personal site may embed the sandbox", async ({ request }) => {
  // pmachre.vercel.app opens TimeCard in a dialog ("Try it here"); every other site is refused.
  const res = await request.get("/");
  const csp = res.headers()["content-security-policy"] ?? "";
  const ancestors = csp.split(";").map((d) => d.trim()).find((d) => d.startsWith("frame-ancestors"));
  expect(ancestors).toBe("frame-ancestors https://pmachre.vercel.app");
});
