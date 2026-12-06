import { Suspense } from "react";

import { AuthStatus } from "@/components/auth/auth-status";
import { AuthStatusSkeleton } from "@/components/auth/auth-status-skeleton";
import { AppShell } from "@/components/layout/app-shell";
import { HeaderSearch } from "@/components/layout/header-search";
import { SiteFooter } from "@/components/layout/site-footer";
import { SiteHeader } from "@/components/layout/site-header";

/** Site header (with the auth slot) and footer. Used by the `(site)` layout and the 404 page. */
export function SiteShell({ children }: { children: React.ReactNode }) {
  return (
    <AppShell
      header={
        <SiteHeader
          search={<HeaderSearch />}
          auth={
            <Suspense fallback={<AuthStatusSkeleton />}>
              <AuthStatus />
            </Suspense>
          }
        />
      }
      footer={<SiteFooter />}
    >
      {children}
    </AppShell>
  );
}
