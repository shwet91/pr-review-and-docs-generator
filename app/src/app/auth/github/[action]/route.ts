import { NextRequest, NextResponse } from "next/server";

export async function GET(request: NextRequest, context: { params: Promise<{ action: string }> }) {
  return forward(request, context);
}

export async function POST(request: NextRequest, context: { params: Promise<{ action: string }> }) {
  return forward(request, context);
}

async function forward(request: NextRequest, { params }: { params: Promise<{ action: string }> }) {
  const { action } = await params;
  const disconnect = request.method === "POST";
  if (disconnect ? action !== "disconnect" : !["connect", "callback", "status"].includes(action)) {
    return new Response(null, { status: 404 });
  }
  const name = process.env.BETTER_AUTH_URL?.startsWith("https://")
    ? "__Secure-better-auth.session_token"
    : "better-auth.session_token";
  const session = request.cookies.get(name);
  const headers = { "Cache-Control": "private, no-store", "Referrer-Policy": "no-referrer" };
  const signIn = () => NextResponse.redirect(new URL("/sign-in", request.url), { status: 303, headers });
  if (!session) {
    return action === "status" ? new Response(null, { status: 401, headers }) : signIn();
  }

  const api = process.env.FASTAPI_URL ?? "http://127.0.0.1:8000";
  const url = new URL(`/auth/github/${action}`, api);
  if (action === "callback") url.search = request.nextUrl.search;
  try {
    const result = await fetch(url, {
      method: request.method,
      headers: {
        Cookie: `${name}=${encodeURIComponent(session.value)}`,
        ...(disconnect && { Origin: request.headers.get("origin") ?? "" }),
      },
      cache: "no-store",
      redirect: "manual",
      signal: AbortSignal.timeout(action === "callback" ? 120000 : 60000),
    });
    if (result.status === 401 && action !== "status") return signIn();
    if (action === "status" && result.ok) {
      return Response.json(await result.json(), { headers });
    }
    const location = result.headers.get("location");
    if (action !== "status" && location && [303, 307].includes(result.status)) {
      if (new URL(location).pathname === request.nextUrl.pathname) return signIn();
      return NextResponse.redirect(location, { status: result.status, headers });
    }
  } catch {
    // Return a dashboard error when the API is unavailable.
  }
  if (action === "status") return new Response(null, { status: 503, headers });
  const error = disconnect ? "disconnectFailed" : "failed";
  return NextResponse.redirect(new URL(`/dashboard?github=${error}`, request.url), { status: 303, headers });
}
