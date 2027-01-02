"use client";

import { authClient } from "@/lib/auth-client";
import { useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";

function GoogleCallbackError() {
  const params = useSearchParams();
  if (!params.has("error")) return null;
  return <p role="alert" className="mt-3 text-sm text-[#f85149]">Google sign-in was unsuccessful. Please try again.</p>;
}

export function GoogleSignInButton({ disabled }: { disabled: boolean }) {
  const [pending, setPending] = useState(false);
  const [failed, setFailed] = useState(false);

  async function signIn() {
    setFailed(false);
    setPending(true);
    try {
      const { error, data } = await authClient.signIn.social({
        provider: "google",
        callbackURL: "/dashboard",
        errorCallbackURL: window.location.pathname,
      });
      if (!error && data?.url) return;
    } catch {
      // The provider or auth endpoint may be unreachable.
    }
    setFailed(true);
    setPending(false);
  }

  return (
    <>
      <button
        type="button"
        onClick={signIn}
        disabled={disabled || pending}
        className="flex w-full items-center justify-center gap-3 rounded-md border border-[#30363d] bg-[#21262d] px-3 py-2.5 text-sm font-medium transition hover:border-[#8b949e] hover:bg-[#30363d] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#58a6ff]"
      >
        <svg aria-hidden width="18" height="18" viewBox="0 0 48 48">
          <path fill="#EA4335" d="M24 9.5c3.5 0 6.6 1.2 9.1 3.6l6.8-6.8C35.8 2.4 30.3 0 24 0 14.6 0 6.5 5.4 2.6 13.2l7.9 6.1C12.4 13.6 17.7 9.5 24 9.5z" />
          <path fill="#4285F4" d="M46.5 24.5c0-1.6-.1-3.1-.4-4.5H24v9h12.7c-.6 3-2.3 5.5-4.8 7.2l7.5 5.8c4.4-4.1 7.1-10.1 7.1-17.5z" />
          <path fill="#FBBC05" d="M10.5 28.7a14.5 14.5 0 0 1 0-9.4l-7.9-6.1a24 24 0 0 0 0 21.6l7.9-6.1z" />
          <path fill="#34A853" d="M24 48c6.5 0 11.9-2.1 15.9-5.8l-7.5-5.8c-2.1 1.4-4.8 2.3-8.4 2.3-6.3 0-11.6-4.1-13.5-9.8l-7.9 6.1C6.5 42.6 14.6 48 24 48z" />
        </svg>
        {pending ? "Connecting to Google..." : "Continue with Google"}
      </button>
      {failed ? (
        <p role="alert" className="mt-3 text-sm text-[#f85149]">Could not connect to Google. Please try again.</p>
      ) : (
        <Suspense fallback={null}>
          <GoogleCallbackError />
        </Suspense>
      )}
    </>
  );
}
