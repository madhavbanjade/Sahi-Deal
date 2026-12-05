import Link from "next/link";

import { cn } from "@/lib/utils";

/** Brand mark: green rounded square with a white check. Decorative. */
export function LogoMark({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 32 32"
      aria-hidden="true"
      focusable="false"
      className={cn("size-8 shrink-0 text-brand", className)}
    >
      <rect width="32" height="32" rx="7" fill="currentColor" />
      <path
        d="M9.5 16.5l4.5 4.5 8.5-9"
        fill="none"
        strokeWidth="2.75"
        strokeLinecap="round"
        strokeLinejoin="round"
        className="stroke-brand-foreground"
      />
    </svg>
  );
}

/** Logo/SahiDeal: mark plus "sahideal" wordmark, linking home. */
export function Logo({ className }: { className?: string }) {
  return (
    <Link
      href="/"
      className={cn(
        "inline-flex shrink-0 items-center gap-2 rounded-lg focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-ring",
        className,
      )}
    >
      <LogoMark />
      <span className="font-heading text-lg leading-none font-semibold text-brand">
        sahideal
      </span>
      {/* Accessible name "sahideal home" keeps the visible wordmark in the name (WCAG 2.5.3). */}
      <span className="sr-only"> home</span>
    </Link>
  );
}
