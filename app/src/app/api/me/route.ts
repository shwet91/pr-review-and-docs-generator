import { NextRequest } from "next/server";

const headers = { "Cache-Control": "private, no-store" };

export async function GET(request: NextRequest) {
  const name = process.env.BETTER_AUTH_URL?.startsWith("https://")
    ? "__Secure-better-auth.session_token"
    : "better-auth.session_token";
  const session = request.cookies.get(name);
  if (!session) {
    return Response.json({ detail: "Sign in required" }, { status: 401, headers });
  }

  const api = process.env.FASTAPI_URL ?? "http://127.0.0.1:8000";
  try {
    const result = await fetch(new URL("/me", api), {
      headers: { Cookie: `${name}=${encodeURIComponent(session.value)}` },
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(10000),
    });
    if (result.ok || result.status === 401) {
      return Response.json(await result.json(), { status: result.status, headers });
    }
  } catch {
    // A backend outage should not be interpreted as a logout.
  }
  return Response.json({ detail: "Session service unavailable" }, { status: 503, headers });
}
