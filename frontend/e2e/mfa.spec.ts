import { createHmac } from "crypto";
import { expect, test } from "@playwright/test";

function base32(secret: string) {
  const alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";
  let bits = "";
  for (const char of secret) bits += alphabet.indexOf(char).toString(2).padStart(5, "0");
  const bytes: number[] = [];
  for (let i = 0; i + 8 <= bits.length; i += 8) bytes.push(parseInt(bits.slice(i, i + 8), 2));
  return Buffer.from(bytes);
}
function code(secret: string, counter: number) {
  const msg = Buffer.alloc(8); msg.writeBigUInt64BE(BigInt(counter));
  const digest = createHmac("sha1", base32(secret)).update(msg).digest();
  const offset = digest[digest.length - 1] & 15;
  return String((digest.readUInt32BE(offset) & 0x7fffffff) % 1000000).padStart(6, "0");
}

test("MFA login waits for second factor before creating a session", async ({ page, request, context }) => {
  const email = "mfa-e2e@example.com";
  const password = "mfa-e2e-password-2026";
  const boot = await request.post("http://127.0.0.1:8000/api/v1/auth/bootstrap", {
    data: { bootstrap_token: "test-bootstrap-token-value", tenant_id: "mfa-e2e-tenant", email, password, role: "admin" },
  });
  expect(boot.status()).toBe(201);
  const login = await request.post("http://127.0.0.1:8000/api/v1/auth/login", { data: { email, password } });
  const token = (await login.json()).access_token;
  const enrollment = await request.post("http://127.0.0.1:8000/api/v1/auth/mfa/enroll", { headers: { Authorization: "Bearer " + token } });
  const secret = (await enrollment.json()).secret;
  const confirm = await request.post("http://127.0.0.1:8000/api/v1/auth/mfa/enroll/confirm", {
    headers: { Authorization: "Bearer " + token },
    data: { code: code(secret, Math.floor(Date.now() / 30000) - 1) },
  });
  expect(confirm.ok()).toBeTruthy();

  await page.goto("/");
  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Password").fill(password);
  const pending = page.waitForResponse(r => r.url().endsWith("/api/session/login") && r.request().method() === "POST");
  await page.getByRole("button", { name: "Sign in" }).click();
  const challenge = await (await pending).json();
  expect(challenge.requires_mfa).toBe(true);
  expect(challenge.access_token).toBeUndefined();
  expect((await context.cookies()).some(c => c.name === "support_session")).toBe(false);
  await page.getByLabel("Authenticator or recovery code").fill(code(secret, Math.floor(Date.now() / 30000)));
  await page.getByRole("button", { name: "Verify and sign in" }).click();
  await expect(page.getByRole("heading", { name: "Review inbox" })).toBeVisible();
  expect((await context.cookies()).some(c => c.name === "support_session" && c.httpOnly)).toBe(true);
});
