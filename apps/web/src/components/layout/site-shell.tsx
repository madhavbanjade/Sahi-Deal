import { Suspense } from "react";

import { AppShell } from "@/components/layout/app-shell";
import { Logo } from "@/components/layout/logo";
import { OfflineBar } from "@/components/layout/offline-bar";
import { SiteFooter } from "@/components/layout/site-footer";
import { SiteHeader } from "@/components/layout/site-header";
import { SavedProvider } from "@/components/saved/saved-provider";

// Header and footer list categories and the running sale (60 s cache), so they stream like pages do.
const headerFallback = (
  <header className="sticky top-0 z-30 border-b border-forest-rule bg-forest text-on-forest">
    <div className="mx-auto flex min-h-[68px] max-w-content items-center px-4 py-3 sm:px-8 lg:px-16">
      <Logo />
    </div>
  </header>
);
const footerFallback = <footer className="min-h-[420px] bg-forest" />;

/** Header, footer, saved offers (hearts, toast, sign-in pop-up) and the offline bar. */
export function SiteShell({ children }: { children: React.ReactNode }) {
  return (
    <SavedProvider>
      <AppShell
        header={
          <Suspense fallback={headerFallback}>
            <SiteHeader />
          </Suspense>
        }
        footer={
          <Suspense fallback={footerFallback}>
            <SiteFooter />
          </Suspense>
        }
      >
        {children}
      </AppShell>
      <OfflineBar />
    </SavedProvider>
  );
}
