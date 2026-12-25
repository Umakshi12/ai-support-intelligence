import { NextRequest, NextResponse } from "next/server";
import { BACKEND_API_URL, isSameOriginMutation, SESSION_COOKIE } from "@/lib/server-session";

export async function POST(request: NextRequest) {
  if (!isSameOriginMutation(request)) {
    return NextResponse.json({ detail: "Cross-origin request blocked." }, { status: 403 });
  }

  const token = request.cookies.get(SESSION_COOKIE)?.value;
  if (!token) return NextResponse.json({ detail: "Session required." }, { status: 401 });

  let payload: unknown;
  try {
    payload = await request.json();
  } catch {
    return NextResponse.json({ detail: "Invalid request body." }, { status: 400 });
  }

  let upstream: Response;
  try {
    upstream = await fetch(`${BACKEND_API_URL}/api/v1/auth/change-password`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
      cache: "no-store",
    });
  } catch {
    return NextResponse.json({ detail: "Authentication service unavailable." }, { status: 502 });
  }

  const body = await upstream.json().catch(() => ({}));
  const response = NextResponse.json(body, { status: upstream.status });
  response.headers.set("cache-control", "no-store");
  if (upstream.ok) {
    // Password change increments auth_version and revokes the cookie's token.
    response.cookies.set(SESSION_COOKIE, "", {
      httpOnly: true,
      secure: process.env.NODE_ENV === "production",
      sameSite: "lax",
      path: "/",
      maxAge: 0,
    });
  }
  return response;
}
