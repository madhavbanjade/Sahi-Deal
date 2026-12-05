import { SiteFooter } from "@/components/layout/site-footer";
import { SiteHeader } from "@/components/layout/site-header";

type AppShellProps = {
  children: React.ReactNode;
  search?: React.ReactNode;
  auth?: React.ReactNode;
};

/** Header, main area and footer. Pages render inside `<main>`. */
export function AppShell({ children, search, auth }: AppShellProps) {
  return (
    <div className="flex min-h-full flex-1 flex-col">
      <SiteHeader search={search} auth={auth} />
      <main className="flex flex-1 flex-col">{children}</main>
      <SiteFooter />
    </div>
  );
}
