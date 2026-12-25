import { NextRequest, NextResponse } from "next/server";
import { BACKEND_API_URL, isSameOriginMutation } from "@/lib/server-session";

export async function POST(request: NextRequest) {
  if (!isSameOriginMutation(request)) return NextResponse.json({ detail: "Cross-origin request blocked." }, { status: 403 });
  const payload = await request.json().catch(() => null);
  if (!payload || typeof payload.token !== "string" || typeof payload.new_password !== "string") {
    return NextResponse.json({ detail: "Reset token and new password are required." }, { status: 400 });
  }
  try {
    const upstream = await fetch(`${BACKEND_API_URL}/api/v1/auth/password/reset`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload), cache: "no-store",
    });
    const body = await upstream.json().catch(() => ({}));
    return NextResponse.json(body, { status: upstream.status });
  } catch {
    return NextResponse.json({ detail: "Password recovery service unavailable." }, { status: 502 });
  }
}
