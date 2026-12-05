import { Suspense } from "react";

import { AuthStatus } from "@/components/auth/auth-status";
import { AuthStatusSkeleton } from "@/components/auth/auth-status-skeleton";
import { AppShell } from "@/components/layout/app-shell";

/** AppShell with the header auth slot. Used by the `(site)` layout and the 404 page. */
export function SiteShell({ children }: { children: React.ReactNode }) {
  return (
    <AppShell
      auth={
        <Suspense fallback={<AuthStatusSkeleton />}>
          <AuthStatus />
        </Suspense>
      }
    >
      {children}
    </AppShell>
  );
}
