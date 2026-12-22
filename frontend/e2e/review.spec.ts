import { expect, test } from "@playwright/test";

test("reviewer can edit and approve a grounded draft without sending a message", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("Email address").fill("e2e-admin@example.com");
  await page.getByLabel("Password").fill("e2e-test-password-2026");
  await page.getByRole("button", { name: "Sign in" }).click();

  await expect(page.getByRole("heading", { name: "Review inbox" })).toBeVisible();
  const draftRow = page.locator(".draft-row").filter({ hasText: "How do I reset my account password?" });
  await expect(draftRow).toBeVisible();
  await draftRow.click();

  const answer = page.locator(".answer-section textarea");
  await expect(answer).toBeEnabled();
  await answer.fill("Select Forgot password on the sign-in page, then follow the instructions sent to your registered email.");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(answer).toHaveValue("Select Forgot password on the sign-in page, then follow the instructions sent to your registered email.");

  await page.getByRole("button", { name: "Approve response" }).click();
  await expect(page.locator(".status-chip")).toHaveText("approved");
  await expect(page.getByText("Draft approved. No customer message was sent.")).toBeVisible();
  await expect(page.locator(".timeline-item")).toHaveCount(3);
  await expect(page.getByRole("button", { name: "Approve response" })).toHaveCount(0);
});
