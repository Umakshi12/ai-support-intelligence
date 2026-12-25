import { NextRequest, NextResponse } from "next/server";
import { BACKEND_API_URL, isSameOriginMutation } from "@/lib/server-session";

export async function POST(request: NextRequest) {
  if (!isSameOriginMutation(request)) return NextResponse.json({ detail: "Cross-origin request blocked." }, { status: 403 });
  const payload = await request.json().catch(() => null);
  if (!payload || typeof payload.email !== "string") return NextResponse.json({ detail: "Email address is required." }, { status: 400 });
  try {
    const upstream = await fetch(`${BACKEND_API_URL}/api/v1/auth/password/forgot`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload), cache: "no-store",
    });
    const body = await upstream.json().catch(() => ({}));
    // Never expose a development token through the public BFF.
    delete body.development_reset_token;
    return NextResponse.json(body, { status: upstream.status });
  } catch {
    return NextResponse.json({ detail: "Password recovery service unavailable." }, { status: 502 });
  }
}
