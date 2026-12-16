import Link from "next/link";

import { HeartIcon } from "@/components/layout/icons";
import { Logo } from "@/components/layout/logo";
import { getSaleEvents } from "@/lib/deals";

const pill =
  "inline-flex min-h-[42px] items-center gap-2 rounded-full font-display text-base no-underline";

/**
 * Forest bar: logo, the main sections and "Saved offers". Categories live in the Offers filters and
 * the Home explorer, so the bar stays the same size however many there are.
 */
export async function SiteHeader() {
  const sales = await getSaleEvents();
  // One running sale opens its offers; several open the Home list to pick from.
  const only = sales.length === 1 ? sales[0] : undefined;
  const salesHref = only ? `/deals?sale=${only.slug}` : "/#sales";
  const links = [
    { href: "/deals", label: "Offers" },
    { href: "/compare", label: "Compare" },
  ];
  return (
    <header className="sticky top-0 z-30 border-b border-forest-2 bg-forest text-white">
      <nav
        aria-label="Main"
        className="mx-auto flex max-w-content flex-wrap items-center justify-between gap-x-6 gap-y-4 px-4 py-3.5 sm:px-8"
      >
        <Logo />
        <ul className="m-0 flex list-none flex-wrap items-center justify-center p-0">
          {links.map((l) => (
            <li key={l.href}>
              <Link
                href={l.href}
                className={`navlink ${pill} px-[11px] font-medium text-white`}
              >
                {l.label}
              </Link>
            </li>
          ))}
          {sales.length > 0 ? (
            <li>
              <Link
                href={salesHref}
                className={`navhot ${pill} ml-[11px] bg-mustard px-4 font-semibold text-mustard-ink`}
              >
                Sales
                <span className="rounded-full bg-mustard-ink px-2 text-sm text-mustard tabular-nums">
                  {sales.length}
                  <span className="sr-only"> running</span>
                </span>
              </Link>
            </li>
          ) : null}
        </ul>
        <Link
          href="/saved"
          className="btn savebtn inline-flex min-h-11 items-center gap-2 rounded-full bg-rust px-[18px] font-display text-base font-semibold text-white no-underline shadow-[0_6px_16px_rgba(0,0,0,0.25)]"
        >
          <HeartIcon />
          Saved offers
        </Link>
      </nav>
    </header>
  );
}
