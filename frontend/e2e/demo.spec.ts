import { expect, test } from "@playwright/test";

test("demo workspace is usable without a backend session", async ({ page }) => {
  await page.goto("/demo");

  await expect(page.getByRole("heading", { name: "Review inbox" })).toBeVisible();
  await expect(page.getByText("TKT-1048").first()).toBeVisible();
  await expect(page.getByText("Refund not received after cancellation").first()).toBeVisible();
  await expect(page.getByText("Delivery is disabled")).toBeVisible();

  await page.getByRole("button", { name: /Approve draft/ }).click();
  await expect(page.getByText("Approved", { exact: true }).first()).toBeVisible();
  await expect(page.getByText("00", { exact: true }).last()).toBeVisible();
});

test("demo triage controls update priority and assignee locally", async ({ page }) => {
  await page.goto("/demo");

  const priority = page.getByLabel("Priority");
  const assignee = page.getByLabel("Assigned to");
  await expect(priority).toHaveValue("High");
  await expect(assignee).toHaveValue("Aisha Khan");

  await priority.selectOption("Urgent");
  await assignee.selectOption("Priya Singh");

  await expect(priority).toHaveValue("Urgent");
  await expect(assignee).toHaveValue("Priya Singh");
  await expect(page.getByText("Assigned to Priya Singh")).toBeVisible();
  await expect(page.getByText("Demo-only triage · not saved to a server")).toBeVisible();
});
