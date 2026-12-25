import type { NextRequest } from "next/server";

export const SESSION_COOKIE = "support_session";
const configuredBackendUrl = process.env.BACKEND_API_URL;
const renderPrivateHostPort = process.env.BACKEND_API_HOSTPORT;
export const BACKEND_API_URL = (
  configuredBackendUrl ||
  (renderPrivateHostPort ? `http://${renderPrivateHostPort}` : "http://localhost:8000")
).replace(/\/$/, "");

export function isSameOriginMutation(request: NextRequest): boolean {
  const origin = request.headers.get("origin");
  const host = request.headers.get("host");
  const forwardedProtocol = request.headers.get("x-forwarded-proto")?.split(",")[0].trim();

  if (!origin || !host) return false;
  try {
    const parsedOrigin = new URL(origin);
    if (parsedOrigin.host !== host || !["http:", "https:"].includes(parsedOrigin.protocol)) return false;
    // When a trusted TLS-terminating proxy supplies the public scheme, enforce it.
    if (forwardedProtocol && parsedOrigin.protocol !== `${forwardedProtocol}:`) return false;
    return true;
  } catch {
    return false;
  }
}
