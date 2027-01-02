import { NextRequest, NextResponse } from "next/server";

export async function GET(request: NextRequest, { params }: { params: Promise<{ action: string }> }) {
  const { action } = await params;
  if (!["connect", "callback", "status"].includes(action)) {
    return new Response(null, { status: 404 });
  }
  const name = process.env.BETTER_AUTH_URL?.startsWith("https://")
    ? "__Secure-better-auth.session_token"
    : "better-auth.session_token";
  const session = request.cookies.get(name);
  const headers = { "Cache-Control": "private, no-store", "Referrer-Policy": "no-referrer" };
  const signIn = () => NextResponse.redirect(new URL("/sign-in", request.url), { headers });
  if (!session) {
    return action === "status" ? new Response(null, { status: 401, headers }) : signIn();
  }

  const api = process.env.FASTAPI_URL ?? "http://127.0.0.1:8000";
  const url = new URL(`/auth/github/${action}`, api);
  if (action === "callback") url.search = request.nextUrl.search;
  try {
    const result = await fetch(url, {
      headers: { Cookie: `${name}=${encodeURIComponent(session.value)}` },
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
  return NextResponse.redirect(new URL("/dashboard?github=failed", request.url), { headers });
}
