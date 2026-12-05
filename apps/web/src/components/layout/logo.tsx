import Image from "next/image";
import Link from "next/link";

import { cn } from "@/lib/utils";

/** Logo/SahiDeal: mark, then "sahi" (brand) and "deal" (text) in Fraunces SemiBold 20. Links home. */
export function Logo({ className }: { className?: string }) {
  return (
    <Link
      href="/"
      className={cn(
        "inline-flex shrink-0 items-center gap-2 rounded-lg focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-ring",
        className,
      )}
    >
      <Image
        src="/auth/logo-mark.svg"
        alt=""
        width={40}
        height={40}
        className="shrink-0"
      />
      <span className="font-heading text-xl leading-none font-semibold">
        <span className="text-brand">sahi</span>
        <span className="text-foreground">deal</span>
      </span>
      {/* Accessible name "sahideal home" keeps the visible wordmark in the name (WCAG 2.5.3). */}
      <span className="sr-only"> home</span>
    </Link>
  );
}
