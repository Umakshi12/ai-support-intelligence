import { expect, test } from "@playwright/test";

test("BFF login keeps bearer token out of browser storage and restores session", async ({ page, context }) => {
  await page.goto("/");
  await page.getByLabel("Email address").fill("e2e-admin@example.com");
  await page.getByLabel("Password").fill("e2e-test-password-2026");

  const loginResponsePromise = page.waitForResponse((response) =>
    response.url().endsWith("/api/session/login") && response.request().method() === "POST"
  );
  await page.getByRole("button", { name: "Sign in" }).click();
  const loginResponse = await loginResponsePromise;
  expect(loginResponse.ok()).toBeTruthy();
  const loginPayload = await loginResponse.json();
  expect(loginPayload.access_token).toBeUndefined();
  expect(loginPayload.user.email).toBe("e2e-admin@example.com");

  await expect(page.getByRole("heading", { name: "Review inbox" })).toBeVisible();
  const cookies = await context.cookies();
  const session = cookies.find((cookie) => cookie.name === "support_session");
  expect(session).toBeTruthy();
  expect(session?.httpOnly).toBe(true);
  expect(session?.sameSite).toBe("Lax");
  expect(session?.secure).toBe(false);
  expect(await page.evaluate(() => window.sessionStorage.getItem("support_access_token"))).toBeNull();
  expect(await page.evaluate(() => window.localStorage.getItem("support_access_token"))).toBeNull();

  await page.getByRole("button", { name: /Team members/ }).click();
  await expect(page.locator(".member-row").getByText("e2e-admin@example.com")).toBeVisible();

  await page.getByLabel("Email address").fill("e2e-reviewer@example.com");
  await page.getByRole("button", { name: "Create invitation" }).click();
  await expect(page.locator(".invite-result")).toContainText("Invitation token (shown once)");
  await expect(page.locator(".invite-result")).toContainText("delivery: not sent");

  await page.reload();
  await expect(page.getByRole("heading", { name: "Review inbox" })).toBeVisible();

  await page.locator('button[title="Sign out"]').click();
  await expect(page.locator(".login-card h1")).toBeVisible();
  expect((await context.cookies()).some((cookie) => cookie.name === "support_session")).toBe(false);
});

test("BFF proxy rejects requests without a session and blocks cross-origin mutations", async ({ request }) => {
  const unauthenticated = await request.get("http://127.0.0.1:3000/api/backend/api/v1/reviews/drafts");
  expect(unauthenticated.status()).toBe(401);

  const crossOrigin = await request.post("http://127.0.0.1:3000/api/session/logout", {
    headers: { Origin: "https://attacker.example" },
  });
  expect(crossOrigin.status()).toBe(403);
});


test("password recovery UI returns a generic response without exposing a reset token", async ({ page }) => {
  await page.goto("/forgot-password");
  await page.getByLabel("Email address").fill("e2e-admin@example.com");
  await page.getByRole("button", { name: "Send reset instructions" }).click();
  await expect(page.getByText(/If an active account matches that address/)).toBeVisible();
  await expect(page.getByText(/development_reset_token/)).toHaveCount(0);
});

test("reset-password UI rejects an invalid one-time link", async ({ page }) => {
  await page.goto("/reset-password?token=invalid-reset-token-value");
  await page.getByLabel("New password", { exact: true }).fill("new-password-long-enough-2026");
  await page.getByLabel("Confirm new password", { exact: true }).fill("new-password-long-enough-2026");
  await page.getByRole("button", { name: "Reset password" }).click();
  await expect(page.getByText(/invalid or expired/i)).toBeVisible();
});
