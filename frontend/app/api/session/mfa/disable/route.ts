import { NextRequest, NextResponse } from "next/server";
import { BACKEND_API_URL, isSameOriginMutation, SESSION_COOKIE } from "@/lib/server-session";

export async function POST(request: NextRequest) {
  if (!isSameOriginMutation(request)) return NextResponse.json({ detail: "Cross-origin request blocked." }, { status: 403 });
  const token = request.cookies.get(SESSION_COOKIE)?.value;
  if (!token) return NextResponse.json({ detail: "Session required." }, { status: 401 });
  const payload = await request.json().catch(() => null);
  if (!payload || typeof payload.current_password !== "string" || typeof payload.code !== "string") {
    return NextResponse.json({ detail: "Password and MFA code are required." }, { status: 400 });
  }
  let upstream: Response;
  try {
    upstream = await fetch(`${BACKEND_API_URL}/api/v1/auth/mfa/disable`, {
      method: "POST", headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
      body: JSON.stringify(payload), cache: "no-store",
    });
  } catch { return NextResponse.json({ detail: "Authentication service unavailable." }, { status: 502 }); }
  const result = await upstream.json().catch(() => ({}));
  const response = NextResponse.json(result, { status: upstream.status });
  if (upstream.ok) response.cookies.delete(SESSION_COOKIE);
  return response;
}
