import { NextRequest, NextResponse } from "next/server";
import { BACKEND_API_URL, isSameOriginMutation, SESSION_COOKIE } from "@/lib/server-session";

export async function POST(request: NextRequest) {
  if (!isSameOriginMutation(request)) return NextResponse.json({ detail: "Cross-origin request blocked." }, { status: 403 });
  let payload: { challenge_token?: string; code?: string };
  try { payload = await request.json(); } catch { return NextResponse.json({ detail: "Invalid MFA verification request." }, { status: 400 }); }
  if (!payload.challenge_token || !payload.code) return NextResponse.json({ detail: "Challenge and code are required." }, { status: 400 });
  let upstream: Response;
  try {
    upstream = await fetch(`${BACKEND_API_URL}/api/v1/auth/mfa/verify`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload), cache: "no-store",
    });
  } catch { return NextResponse.json({ detail: "Authentication service unavailable." }, { status: 502 }); }
  const result = await upstream.json().catch(() => ({}));
  if (!upstream.ok) return NextResponse.json(result, { status: upstream.status });
  if (typeof result.access_token !== "string" || !result.user) return NextResponse.json({ detail: "MFA verification returned an invalid session." }, { status: 502 });
  const response = NextResponse.json({ user: result.user, expires_in: result.expires_in });
  response.cookies.set(SESSION_COOKIE, result.access_token, {
    httpOnly: true, secure: process.env.NODE_ENV === "production", sameSite: "lax", path: "/",
    maxAge: Math.max(1, Number(result.expires_in) || 3600),
  });
  return response;
}
