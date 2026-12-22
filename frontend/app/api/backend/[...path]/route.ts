import { NextRequest, NextResponse } from "next/server";
import { BACKEND_API_URL, isSameOriginMutation, SESSION_COOKIE } from "@/lib/server-session";

type RouteContext = { params: Promise<{ path: string[] }> };

async function proxy(request: NextRequest, context: RouteContext) {
  if (!["GET", "POST", "PATCH", "DELETE"].includes(request.method)) {
    return NextResponse.json({ detail: "Method not allowed." }, { status: 405 });
  }
  if (request.method !== "GET" && !isSameOriginMutation(request)) {
    return NextResponse.json({ detail: "Cross-origin request blocked." }, { status: 403 });
  }

  const token = request.cookies.get(SESSION_COOKIE)?.value;
  if (!token) return NextResponse.json({ detail: "Session required." }, { status: 401 });

  const { path } = await context.params;
  const safePath = path.map((part) => encodeURIComponent(part)).join("/");
  const upstreamUrl = `${BACKEND_API_URL}/${safePath}${request.nextUrl.search}`;
  const headers: Record<string, string> = { Authorization: `Bearer ${token}` };
  const contentType = request.headers.get("content-type");
  if (contentType) headers["Content-Type"] = contentType;

  let upstream: Response;
  try {
    upstream = await fetch(upstreamUrl, {
      method: request.method,
      headers,
      body: request.method === "GET" ? undefined : await request.arrayBuffer(),
      cache: "no-store",
    });
  } catch {
    return NextResponse.json({ detail: "Backend service unavailable." }, { status: 502 });
  }

  const body = await upstream.arrayBuffer();
  const responseHeaders = new Headers();
  const upstreamType = upstream.headers.get("content-type");
  if (upstreamType) responseHeaders.set("content-type", upstreamType);
  responseHeaders.set("cache-control", "no-store");
  const response = new NextResponse(body, { status: upstream.status, headers: responseHeaders });
  if (upstream.status === 401) response.cookies.delete(SESSION_COOKIE);
  return response;
}

export const GET = proxy;
export const POST = proxy;
export const PATCH = proxy;
export const DELETE = proxy;
