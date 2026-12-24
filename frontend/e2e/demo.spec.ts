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
