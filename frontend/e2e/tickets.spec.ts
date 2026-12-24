import { expect, test } from "@playwright/test";

test("authenticated ticket workspace creates and triages a tenant ticket", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("Email address").fill("e2e-admin@example.com");
  await page.getByLabel("Password").fill("e2e-test-password-2026");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { name: "Review inbox" })).toBeVisible();

  await page.getByRole("link", { name: /Ticket queue/ }).click();
  await expect(page.getByRole("heading", { name: "Ticket queue" })).toBeVisible();

  await page.getByLabel("Subject").fill("Production webhook delivery is delayed");
  await page.getByLabel("Description").fill("Our workspace webhook events are arriving later than expected.");
  await page.locator(".tickets-create").getByLabel("Priority").selectOption("urgent");
  await page.getByRole("button", { name: "Create ticket" }).click();

  await expect(page.getByText("Created TKT-", { exact: false })).toBeVisible();
  await expect(page.getByText("Production webhook delivery is delayed").last()).toBeVisible();
  await expect(page.getByText("Human approval required")).toBeVisible();

  await page.locator(".ticket-triage-form").getByLabel("Priority").selectOption("high");
  await page.getByLabel("Assigned to").selectOption({ label: "e2e-admin@example.com · admin" });
  await expect(page.getByText("triage updated", { exact: true })).toBeVisible();
  await expect(page.getByText("Updated from the ticket workspace")).toBeVisible();
});
