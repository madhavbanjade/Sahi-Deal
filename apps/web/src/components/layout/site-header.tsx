import { Container } from "@/components/layout/container";
import { Logo } from "@/components/layout/logo";

type SiteHeaderProps = {
  /** Search box (Phase 10). Middle of the bar from `sm`, own full-width row below it. */
  search?: React.ReactNode;
  /** Signed-in user menu or sign-in link (Phase 5). Right end of the bar. */
  auth?: React.ReactNode;
};

export function SiteHeader({ search, auth }: SiteHeaderProps) {
  return (
    <header className="border-b border-border bg-surface">
      <Container className="flex min-h-16 flex-wrap items-center gap-x-6 gap-y-3 py-3 sm:min-h-19">
        <Logo />
        {search ? (
          <div className="order-last w-full sm:order-none sm:w-auto sm:min-w-0 sm:flex-1">
            {search}
          </div>
        ) : null}
        {auth ? (
          <div className="ml-auto flex shrink-0 items-center gap-2">{auth}</div>
        ) : null}
      </Container>
    </header>
  );
}
