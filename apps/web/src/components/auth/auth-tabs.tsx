import Link from "next/link";

import { cn } from "@/lib/utils";

const TABS = [
  { href: "/login", label: "Sign in", key: "login" },
  { href: "/signup", label: "Sign up", key: "signup" },
] as const;

export type AuthTab = (typeof TABS)[number]["key"];

/** Sign in / Sign up switch. They are links to the two pages, not ARIA tabs. */
export function AuthTabs({ current }: { current: AuthTab }) {
  return (
    <nav
      aria-label="Account"
      className="flex gap-1 rounded-xl bg-background p-1"
    >
      {TABS.map((tab) => {
        const active = tab.key === current;
        return (
          <Link
            key={tab.key}
            href={tab.href}
            aria-current={active ? "page" : undefined}
            className={cn(
              "flex-1 rounded-full px-3.5 py-2 text-center text-caption outline-none focus-visible:ring-3 focus-visible:ring-ring/50",
              active
                ? "bg-brand text-brand-foreground"
                : "border border-border bg-surface text-foreground",
            )}
          >
            {tab.label}
          </Link>
        );
      })}
    </nav>
  );
}
