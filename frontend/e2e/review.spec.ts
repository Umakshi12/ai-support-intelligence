import { expect, test } from "@playwright/test";

test("reviewer can edit and approve a grounded draft without sending a message", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("Email address").fill("e2e-admin@example.com");
  await page.getByLabel("Password").fill("e2e-test-password-2026");
  await page.getByRole("button", { name: "Sign in" }).click();

  await expect(page.getByRole("heading", { name: "Review inbox" })).toBeVisible();
  await expect(page.getByText("Account Help Guide")).toBeVisible();
  const answer = page.locator(".answer-section textarea");
  await expect(answer).toBeEnabled();
  await expect(answer).toHaveValue("Use the password reset link on the sign-in screen. Follow the email instructions to choose a new password.");
  await answer.fill("Select Forgot password on the sign-in page, then follow the instructions sent to your registered email.");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(answer).toHaveValue("Select Forgot password on the sign-in page, then follow the instructions sent to your registered email.");

  await page.getByRole("button", { name: "Approve response" }).click();
  await expect(page.locator(".status-chip")).toHaveText("approved");
  await expect(page.getByText("Draft approved. No customer message was sent.")).toBeVisible();
  await expect(page.locator(".timeline-item")).toHaveCount(3);
  await expect(page.getByRole("button", { name: "Approve response" })).toHaveCount(0);
});


test("reviewer cannot approve insufficient evidence and can reject the draft", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("Email address").fill("e2e-admin@example.com");
  await page.getByLabel("Password").fill("e2e-test-password-2026");
  await page.getByRole("button", { name: "Sign in" }).click();

  await expect(page.getByRole("heading", { name: "Review inbox" })).toBeVisible();
  await expect(page.getByText("Account Help Guide")).toBeVisible();
  const insufficientRow = page.locator(".draft-row").filter({
    hasText: "Can you guarantee a refund for a used annual subscription?",
  });
  await expect(insufficientRow).toBeVisible();
  await insufficientRow.click();

  await expect(page.locator(".answer-section textarea")).toHaveValue(
    "I don't have enough verified information to confirm refund eligibility. A support specialist should review this request.",
  );
  await expect(page.getByRole("button", { name: "Approve response" })).toBeDisabled();
  await page.getByRole("button", { name: "Reject", exact: true }).click();

  await expect(page.locator(".status-chip")).toHaveText("rejected");
  await expect(page.getByText("Draft rejected.")).toBeVisible();
  await expect(page.locator(".timeline-item")).toHaveCount(2);
  await expect(page.getByRole("button", { name: "Approve response" })).toHaveCount(0);
});
