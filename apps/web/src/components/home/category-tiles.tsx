import Image from "next/image";
import Link from "next/link";

import { CATEGORIES, type CategorySlug } from "@/lib/deals";

/** "Shop by category" (Figma 6:467 / 12:687). */
export function CategoryTiles() {
  return (
    <section aria-labelledby="categories-title" className="flex flex-col gap-5">
      <h2 id="categories-title" className="text-section-sm sm:text-section">
        Shop by category
      </h2>
      <ul className="grid gap-3 sm:grid-cols-2 sm:gap-5 lg:grid-cols-4">
        {(Object.keys(CATEGORIES) as CategorySlug[]).map((slug) => {
          const { name, blurb, icon } = CATEGORIES[slug];
          return (
            <li key={slug}>
              <Link
                href={`/deals?category=${slug}`}
                className="flex h-full flex-col gap-3 rounded-xl border border-border bg-surface p-4 transition-colors hover:border-brand focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:outline-none sm:p-6"
              >
                <Image src={icon} alt="" width={32} height={32} />
                <span className="text-h2">{name}</span>
                <span className="text-body text-muted-foreground">{blurb}</span>
              </Link>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
