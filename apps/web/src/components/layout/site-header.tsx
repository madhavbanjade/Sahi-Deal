import Link from "next/link";

import { Container } from "@/components/layout/container";

type SiteHeaderProps = {
  /** Search box (Phase 10). Takes the full row on small screens. */
  search?: React.ReactNode;
  /** Signed-in user menu or sign-in links (Phase 5). */
  auth?: React.ReactNode;
};

export function SiteHeader({ search, auth }: SiteHeaderProps) {
  return (
    <header className="sticky top-0 z-40 border-b bg-background/90 backdrop-blur supports-[backdrop-filter]:bg-background/70">
      <Container className="flex flex-wrap items-center gap-x-4 gap-y-2 py-3">
        <Link
          href="/"
          className="font-heading text-lg font-semibold tracking-tight"
        >
          Sahi Deal
        </Link>
        <div className="order-last w-full sm:order-none sm:w-auto sm:flex-1">
          {search}
        </div>
        <div className="ml-auto flex items-center gap-2 sm:ml-0">{auth}</div>
      </Container>
    </header>
  );
}
