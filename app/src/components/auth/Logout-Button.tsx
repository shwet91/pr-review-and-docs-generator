
"use client";

import { authClient } from "@/lib/auth-client";
import { useState } from "react";

interface LogoutButtonProps {
  className?: string;
}

export default function LogoutButton({
  className,
}: LogoutButtonProps) {
  const [failed, setFailed] = useState(false);
  const [loading, setLoading] = useState(false);

  async function handleLogout() {
    setFailed(false);
    setLoading(true);

    try {
      const { error } = await authClient.signOut();
      if (error) {
        setFailed(true);
        return;
      }
      window.location.replace("/");
    } catch {
      setFailed(true);
    } finally {
      setLoading(false);
    }
  }

  return (
    <button
      type="button"
      onClick={handleLogout}
      disabled={loading}
      aria-live="polite"
      className={
        className ??
        "rounded-lg bg-red-600 px-4 py-2 text-white hover:bg-red-700 disabled:opacity-50"
      }
    >
      {loading ? "Logging out..." : failed ? "Logout failed. Retry" : "Logout"}
    </button>
  );
}
