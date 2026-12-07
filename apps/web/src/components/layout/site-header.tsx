import Link from "next/link";

import { HeartIcon } from "@/components/layout/icons";
import { Logo } from "@/components/layout/logo";
import { getCategories, getSaleEvents } from "@/lib/deals";

const pill =
  "inline-flex min-h-[42px] items-center gap-2 rounded-full font-display text-base no-underline";

/** Forest bar: logo, category links, the running sale (if any) and "Saved offers". */
export async function SiteHeader() {
  const [categories, sales] = await Promise.all([
    getCategories(),
    getSaleEvents(),
  ]);
  const sale = sales[0];
  return (
    <header className="sticky top-0 z-30 border-b border-forest-2 bg-forest text-white">
      <nav
        aria-label="Main"
        className="mx-auto flex max-w-content flex-wrap items-center justify-between gap-x-6 gap-y-4 px-4 py-3.5 sm:px-8"
      >
        <Logo />
        <ul className="m-0 flex list-none flex-wrap items-center justify-center p-0">
          {categories.map((c) => (
            <li key={c.slug}>
              <Link
                href={`/deals?category=${c.slug}`}
                className={`navlink ${pill} px-[11px] font-medium text-white`}
              >
                {c.name}
              </Link>
            </li>
          ))}
          {sale ? (
            <li>
              <Link
                href={`/deals?sale=${sale.slug}`}
                className={`navhot ${pill} ml-[11px] bg-mustard px-4 font-semibold text-mustard-ink`}
              >
                {sale.name}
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
