import { NextRequest, NextResponse } from "next/server";
import { BACKEND_API_URL, SESSION_COOKIE } from "@/lib/server-session";

export async function GET(request: NextRequest) {
  const token = request.cookies.get(SESSION_COOKIE)?.value;
  if (!token) return NextResponse.json({ detail: "Session required." }, { status: 401 });

  let upstream: Response;
  try {
    upstream = await fetch(`${BACKEND_API_URL}/api/v1/auth/me`, {
      headers: { Authorization: `Bearer ${token}` },
      cache: "no-store",
    });
  } catch {
    return NextResponse.json({ detail: "Authentication service unavailable." }, { status: 502 });
  }

  const payload = await upstream.json().catch(() => ({}));
  const response = NextResponse.json(payload, { status: upstream.status });
  if (upstream.status === 401) response.cookies.delete(SESSION_COOKIE);
  return response;
}
