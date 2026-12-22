import type { NextRequest } from "next/server";

export const SESSION_COOKIE = "support_session";
export const BACKEND_API_URL = (process.env.BACKEND_API_URL || "http://localhost:8000").replace(/\/$/, "");

export function isSameOriginMutation(request: NextRequest): boolean {
  const origin = request.headers.get("origin");
  return origin !== null && origin === request.nextUrl.origin;
}
