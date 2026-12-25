import { NextRequest, NextResponse } from "next/server";
import { BACKEND_API_URL, isSameOriginMutation, SESSION_COOKIE } from "@/lib/server-session";

export async function POST(request: NextRequest) {
  if (!isSameOriginMutation(request)) return NextResponse.json({ detail: "Cross-origin request blocked." }, { status: 403 });
  let credentials: { email?: string; password?: string };
  try { credentials = await request.json(); } catch { return NextResponse.json({ detail: "Invalid login request." }, { status: 400 }); }
  let upstream: Response;
  try {
    upstream = await fetch(`${BACKEND_API_URL}/api/v1/auth/login`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(credentials), cache: "no-store",
    });
  } catch { return NextResponse.json({ detail: "Authentication service unavailable." }, { status: 502 }); }
  const payload = await upstream.json().catch(() => ({}));
  if (!upstream.ok) return NextResponse.json(payload, { status: upstream.status });
  if (payload.requires_mfa === true && typeof payload.challenge_token === "string") {
    return NextResponse.json({ requires_mfa: true, challenge_token: payload.challenge_token, expires_in: payload.expires_in });
  }
  if (typeof payload.access_token !== "string" || !payload.user) {
    return NextResponse.json({ detail: "Authentication service returned an invalid session." }, { status: 502 });
  }
  const response = NextResponse.json({ user: payload.user, expires_in: payload.expires_in });
  response.cookies.set(SESSION_COOKIE, payload.access_token, {
    httpOnly: true, secure: process.env.NODE_ENV === "production", sameSite: "lax", path: "/",
    maxAge: Math.max(1, Number(payload.expires_in) || 3600),
  });
  return response;
}
