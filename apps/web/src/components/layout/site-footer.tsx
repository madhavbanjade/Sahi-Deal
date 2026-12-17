import { cacheLife } from "next/cache";
import Link from "next/link";

import { LogoMark } from "@/components/layout/logo";
import { NewsletterForm } from "@/components/layout/newsletter-form";
import { getCategories, getSaleEvents } from "@/lib/deals";

function Column({
  title,
  links,
}: {
  title: string;
  links: { href: string; label: string }[];
}) {
  return (
    <nav aria-label={title} className="min-w-0">
      <h3 className="m-0 mb-4 text-sm font-medium text-on-forest-label">
        {title}
      </h3>
      <ul className="m-0 flex list-none flex-col gap-2.5 p-0">
        {links.map((l) => (
          <li key={l.href}>
            <Link
              href={l.href}
              className="flink text-base text-on-forest no-underline"
            >
              {l.label}
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}

/** The copyright year: read inside a cache so prerendering stays allowed. */
async function year(): Promise<number> {
  "use cache";
  cacheLife("days");
  return new Date().getFullYear();
}

/** Newsletter band, logo and blurb, link columns and the fine print. */
export async function SiteFooter() {
  const [categories, sales, thisYear] = await Promise.all([
    getCategories(),
    getSaleEvents(),
    year(),
  ]);
  const shop = [
    ...categories.map((c) => ({
      href: `/deals?category=${c.slug}`,
      label: c.name,
    })),
    ...sales
      .slice(0, 1)
      .map((s) => ({ href: `/deals?sale=${s.slug}`, label: s.name })),
    { href: "/deals", label: "All categories" },
  ];
  return (
    <footer className="bg-forest text-on-forest">
      <div className="mx-auto max-w-content px-4 pt-16 sm:px-8 lg:px-16">
        <div className="grid gap-x-16 gap-y-8 border-b border-forest-rule pb-14 lg:grid-cols-[minmax(0,5fr)_minmax(0,6fr)] lg:items-end">
          <div>
            <h2 className="m-0 max-w-[16ch] font-display text-[clamp(2rem,1.4rem+2vw,2.75rem)]/[1.05] font-medium tracking-[-0.03em]">
              The week&apos;s lowest prices, every Friday.
            </h2>
            <p className="mt-3 mb-0 max-w-[44ch] leading-normal text-on-forest-soft">
              One short email with the biggest price drops we found. No spam,
              unsubscribe any time.
            </p>
          </div>
          <NewsletterForm />
        </div>
        <div className="grid gap-x-8 gap-y-10 pt-14 pb-12 sm:grid-cols-2 lg:grid-cols-[minmax(0,5fr)_minmax(0,3fr)_minmax(0,3fr)]">
          <div className="sm:col-span-2 lg:col-span-1">
            <span role="img" aria-label="Sahi Deal">
              <LogoMark size={56} />
            </span>
            <p className="mt-5 mb-0 max-w-[38ch] leading-relaxed text-on-forest-soft">
              We compare offers from shops across Nepal so you always see the
              lowest price first. Offers are removed as soon as they end.
            </p>
          </div>
          <Column title="Shop" links={shop} />
          <Column
            title="Sahi Deal"
            links={[
              { href: "/#how-it-works", label: "How it works" },
              { href: "/saved", label: "Saved offers" },
            ]}
          />
        </div>
        <div className="flex flex-wrap justify-between gap-3 border-t border-forest-rule pt-[22px] pb-7 text-sm text-on-forest-fine">
          <span>© {thisYear} Sahi Deal, Kathmandu, Nepal</span>
          <span>
            Prices come from each shop&apos;s own website. Please check the
            price there before you pay.
          </span>
        </div>
      </div>
    </footer>
  );
}
