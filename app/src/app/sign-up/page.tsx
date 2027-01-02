"use client";

import { useState } from "react";
import Link from "next/link";
import { authClient } from "@/lib/auth-client";
import { GoogleSignInButton } from "@/components/auth/GoogleSignInButton";
import { Bricolage_Grotesque, Inter } from "next/font/google";

const display = Bricolage_Grotesque({ subsets: ["latin"], variable: "--font-display", weight: ["500", "700"] });
const sans = Inter({ subsets: ["latin"], variable: "--font-sans" });

const BRAND = "Commitly";

const inputClass =
  "w-full rounded-md border border-[#30363d] bg-[#0d1117] px-3 py-2.5 text-sm text-[#e6edf3] placeholder:text-[#6e7681] transition focus:border-[#1f6feb] focus:outline-none focus:ring-1 focus:ring-[#1f6feb]";

export default function SignUpPage() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSignUp(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (loading) return;

    setError("");
    setLoading(true);

    try {
      const { error } = await authClient.signUp.email({
        name: name.trim(),
        email: email.trim(),
        password,
      });
      if (error) {
        setError(error.message || "Sign up failed");
        return;
      }
      window.location.replace("/dashboard");
    } catch {
      setError("Could not reach the authentication service. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main
      className={`${display.variable} ${sans.variable} flex min-h-screen flex-col items-center justify-center bg-[#0d1117] px-4 py-10 font-[family-name:var(--font-sans)] text-[#e6edf3] antialiased`}
    >
      <Link href="/" className="mb-6 font-[family-name:var(--font-display)] text-2xl font-bold tracking-tight">
        {BRAND}
      </Link>

      <div className="w-full max-w-[400px]">
        <div className="rounded-md border border-[#30363d] bg-[#161b22] p-8">
          <h1 className="font-[family-name:var(--font-display)] text-2xl font-bold tracking-tight">Create your account</h1>
          <p className="mb-6 mt-1 text-sm text-[#9da7b3]">Start turning commits into documentation.</p>

          <GoogleSignInButton disabled={loading} />

          <div className="my-5 flex items-center gap-3" aria-hidden>
            <div className="h-px flex-1 bg-[#30363d]" />
            <span className="text-xs uppercase tracking-wider text-[#6e7681]">or</span>
            <div className="h-px flex-1 bg-[#30363d]" />
          </div>

          <form onSubmit={handleSignUp} className="space-y-4">
            <div>
              <label htmlFor="name" className="mb-1.5 block text-sm font-medium">
                Full name
              </label>
              <input
                id="name"
                type="text"
                autoComplete="name"
                placeholder="Ada Lovelace"
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
                className={inputClass}
              />
            </div>

            <div>
              <label htmlFor="email" className="mb-1.5 block text-sm font-medium">
                Email
              </label>
              <input
                id="email"
                type="email"
                autoComplete="email"
                placeholder="you@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                className={inputClass}
              />
            </div>

            <div>
              <label htmlFor="password" className="mb-1.5 block text-sm font-medium">
                Password
              </label>
              <input
                id="password"
                type="password"
                autoComplete="new-password"
                placeholder="Password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                minLength={8}
                required
                aria-describedby="password-hint"
                className={inputClass}
              />
              <p id="password-hint" className="mt-1.5 text-xs text-[#8b949e]">
                Use at least 8 characters.
              </p>
            </div>

            {error && (
              <p
                role="alert"
                className="rounded-md border border-[rgba(248,81,73,0.4)] bg-[rgba(248,81,73,0.1)] px-3 py-2 text-sm text-[#f85149]"
              >
                {error}
              </p>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-md border border-[rgba(240,246,252,0.1)] bg-[#238636] px-3 py-2.5 text-sm font-medium text-white transition hover:bg-[#2ea043] disabled:cursor-not-allowed disabled:opacity-60 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#58a6ff]"
            >
              {loading ? "Creating account..." : "Sign up"}
            </button>
          </form>
        </div>

        <p className="mt-4 rounded-md border border-[#30363d] px-4 py-4 text-center text-sm text-[#9da7b3]">
          Already have an account?{" "}
          <Link href="/sign-in" className="font-medium text-[#58a6ff] hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </main>
  );
}