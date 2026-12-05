"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { browserApi, unwrap } from "@/lib/api";

export function LogoutButton() {
  const router = useRouter();
  const [pending, setPending] = useState(false);
  const [failed, setFailed] = useState(false);

  async function onClick() {
    setPending(true);
    setFailed(false);
    try {
      await unwrap(browserApi.POST("/auth/logout"));
    } catch (error) {
      console.error("[logout] failed:", error);
      setFailed(true);
      setPending(false);
      return;
    }
    router.push("/");
    router.refresh();
    setPending(false);
  }

  return (
    <div className="flex items-center gap-2">
      {failed ? (
        <p role="alert" className="text-xs text-destructive">
          Couldn&apos;t sign out. Try again.
        </p>
      ) : null}
      <Button
        type="button"
        variant="outline"
        onClick={onClick}
        disabled={pending}
      >
        Sign out
      </Button>
    </div>
  );
}
