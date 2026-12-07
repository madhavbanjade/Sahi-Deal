import { Suspense } from "react";

import { CategoryExplorer } from "@/components/home/category-explorer";
import { Hero } from "@/components/home/hero";
import { SalesRunning } from "@/components/home/sales-running";
import {
  CompareBlock,
  EndingSoon,
  HowItWorks,
} from "@/components/home/sections";
import type { Schemas } from "@/lib/api";
import {
  CATEGORIES,
  getCategoryStats,
  getCompare,
  getDeals,
  getPopularSearches,
  getSaleEvents,
  getStores,
  parseCategory,
} from "@/lib/deals";

import Loading from "./loading";

/** The first of `deals` that more than one shop sells, else the first that matched at all. */
async function pickCompare(
  deals: Schemas["DealResponse"][],
): Promise<Schemas["CompareResponse"] | null> {
  let fallback: Schemas["CompareResponse"] | null = null;
  for (const d of deals) {
    const c = await getCompare({ product_id: d.id });
    if (c && c.offers.length > 1) return c;
    fallback ??= c;
  }
  return fallback;
}

// Its own boundary, not only loading.tsx: navigations inside (site) keep that one mounted.
export default function Home() {
  return (
    <Suspense fallback={<Loading />}>
      <HomeView />
    </Suspense>
  );
}

async function HomeView() {
  const [popular, top, stores, stats, ending, sales] = await Promise.all([
    getPopularSearches(4),
    getDeals({ sort: "discount_desc", page_size: 6 }),
    getStores(),
    getCategoryStats(),
    getDeals({ sort: "ending_soon", ending_within_days: 30, page_size: 8 }),
    getSaleEvents(),
  ]);
  const [explorer, compare] = await Promise.all([
    Promise.all(
      stats.map(async (c) => {
        const slug = parseCategory(c.slug);
        const deals = slug
          ? (await getDeals({ category: slug, page_size: 4 })).items
          : [];
        return { ...c, blurb: slug ? CATEGORIES[slug].blurb : "", deals };
      }),
    ),
    pickCompare(top.items),
  ]);
  // Until people have searched, suggest the categories themselves.
  const chips =
    popular.length > 0 ? popular : stats.map((c) => c.name).slice(0, 4);

  return (
    <>
      <Hero popular={chips} top={top.items} stores={stores} />
      <div className="mx-auto max-w-content px-4 sm:px-8">
        <CategoryExplorer categories={explorer} />
        {compare ? <CompareBlock compare={compare} /> : null}
        {ending.items.length > 0 ? <EndingSoon deals={ending.items} /> : null}
        {sales.length > 0 ? <SalesRunning events={sales} /> : null}
        <HowItWorks
          term={(chips[0] ?? "running shoes").toLowerCase()}
          offers={compare?.offers ?? top.items.slice(0, 3)}
        />
      </div>
    </>
  );
}
