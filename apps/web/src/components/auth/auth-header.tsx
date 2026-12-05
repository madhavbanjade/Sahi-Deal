import Image from "next/image";
import Link from "next/link";

import { Logo } from "@/components/layout/logo";

/** Header for the sign-in and sign-up pages: logo plus a way back to the offers. */
export function AuthHeader() {
  return (
    <header className="border-b border-border bg-surface">
      <div className="flex items-center justify-between px-4 py-4 lg:px-24 lg:py-5">
        <Logo />
        {/* Desktop: text link. Below lg: icon link. `hidden` keeps only one in the accessibility tree. */}
        <Link
          href="/"
          className="hidden rounded-lg text-[15px] font-medium text-foreground focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-ring lg:inline"
        >
          Back to offers
        </Link>
        <Link
          href="/"
          aria-label="Back to offers"
          className="rounded-lg focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-ring lg:hidden"
        >
          <Image src="/auth/close.svg" alt="" width={24} height={24} />
        </Link>
      </div>
    </header>
  );
}
