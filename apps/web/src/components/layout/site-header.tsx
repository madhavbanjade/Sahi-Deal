import Link from "next/link";

import { HeartIcon } from "@/components/layout/icons";
import { Logo } from "@/components/layout/logo";
import { getCategories, getSaleEvents } from "@/lib/deals";

const link =
  "navlink inline-flex min-h-11 items-center gap-2 rounded-full px-3.5 font-display text-base font-medium text-on-forest no-underline";

/**
 * The forest slab: the logo with the main sections and the categories beside it, and Saved offers at
 * the far edge. The category links are left out between `sm` and `xl`, where the bar would wrap.
 */
export async function SiteHeader() {
  const [sales, categories] = await Promise.all([
    getSaleEvents(),
    getCategories(),
  ]);
  // One running sale opens its offers; several open the Home list to pick from.
  const only = sales.length === 1 ? sales[0] : undefined;
  const salesHref = only ? `/deals?sale=${only.slug}` : "/#sales";
  return (
    <header className="sticky top-0 z-30 border-b border-forest-rule bg-forest text-on-forest">
      <nav
        aria-label="Main"
        className="mx-auto flex max-w-content flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3 sm:px-8 lg:px-16"
      >
        <Logo />
        <ul className="order-3 m-0 flex w-full list-none items-center gap-1 overflow-x-auto p-0 sm:order-none sm:w-auto">
          <li>
            <Link href="/deals" className={link}>
              Offers
            </Link>
          </li>
          <li>
            <Link href="/compare" className={link}>
              Compare
            </Link>
          </li>
          {sales.length > 0 ? (
            <li>
              <Link href={salesHref} className={link}>
                Sales
                <span className="rounded-full bg-mustard px-2 text-sm font-semibold text-mustard-ink tabular-nums">
                  {sales.length}
                  <span className="sr-only"> running</span>
                </span>
              </Link>
            </li>
          ) : null}
          {categories.map((c) => (
            <li key={c.slug} className="sm:max-xl:hidden">
              <Link
                href={`/deals?category=${c.slug}`}
                className={`${link} whitespace-nowrap`}
              >
                {c.name}
              </Link>
            </li>
          ))}
        </ul>
        <Link
          href="/saved"
          className="btn navlink ml-auto inline-flex min-h-11 items-center gap-2 rounded-full border border-forest-line px-4 font-display text-base font-medium text-on-forest no-underline"
        >
          <span className="text-mustard">
            <HeartIcon />
          </span>
          Saved offers
        </Link>
      </nav>
    </header>
  );
}
