import { AuthFooter } from "@/components/auth/auth-footer";
import { AuthHeader } from "@/components/auth/auth-header";
import { AppShell } from "@/components/layout/app-shell";

/** Shell for /login and /signup: auth header and footer, no header auth slot. */
export default function AuthLayout({ children }: LayoutProps<"/">) {
  return (
    <AppShell header={<AuthHeader />} footer={<AuthFooter />}>
      {children}
    </AppShell>
  );
}
