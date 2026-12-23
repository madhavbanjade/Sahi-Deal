import { Suspense } from "react";

import { CategoryExplorer } from "@/components/home/category-explorer";
import { Hero } from "@/components/home/hero";
import { SalesRunning } from "@/components/home/sales-running";
import {
  CompareBlock,
  HowItWorks,
  OfferRail,
} from "@/components/home/sections";
import {
  CATEGORIES,
  getCategoryStats,
  getDeals,
  getPopularSearches,
  getSaleEvents,
  getStores,
  parseCategory,
  pickCompare,
} from "@/lib/deals";

import Loading from "./loading";

// Its own boundary, not only loading.tsx: navigations inside (site) keep that one mounted.
export default function Home() {
  return (
    <Suspense fallback={<Loading />}>
      <HomeView />
    </Suspense>
  );
}

async function HomeView() {
  const [popular, top, stores, stats, ending, sales, fresh] = await Promise.all(
    [
      getPopularSearches(4),
      getDeals({ sort: "discount_desc", page_size: 8 }),
      getStores(),
      getCategoryStats(),
      getDeals({ sort: "ending_soon", ending_within_days: 30, page_size: 8 }),
      getSaleEvents(),
      getDeals({ new_today: true, sort: "newest", page_size: 8 }),
    ],
  );
  const [explorer, compare] = await Promise.all([
    Promise.all(
      stats.map(async (c) => {
        const slug = parseCategory(c.slug);
        const deals = slug
          ? (await getDeals({ category: slug, page_size: 12 })).items
          : [];
        return { ...c, blurb: slug ? CATEGORIES[slug].blurb : "", deals };
      }),
    ),
    pickCompare(top.items.slice(0, 6)),
  ]);
  // Until people have searched, suggest the categories themselves.
  const chips =
    popular.length > 0 ? popular : stats.map((c) => c.name).slice(0, 4);

  return (
    <>
      <Hero popular={chips} top={top.items} stores={stores} />
      <CategoryExplorer categories={explorer} />
      {sales.length > 0 ? <SalesRunning events={sales} /> : null}
      {compare ? <CompareBlock compare={compare} /> : null}
      {ending.items.length > 0 ? (
        <OfferRail
          id="end-title"
          title="Ending soon"
          lead="Grab these before the offer runs out."
          href="/deals?sort=ending_soon"
          link="See all offers"
          deals={ending.items}
          tinted
        />
      ) : null}
      {top.items.length > 0 ? (
        <OfferRail
          id="top-title"
          title="Biggest discounts"
          lead="The deepest cuts across every shop, right now."
          href="/deals"
          link="See all by discount"
          deals={top.items}
        />
      ) : null}
      {fresh.items.length > 0 ? (
        <OfferRail
          id="new-title"
          title="New today"
          lead="Offers we first saw today."
          href="/deals?new_today=true&sort=newest"
          link="See all new offers"
          deals={fresh.items}
          tinted
        />
      ) : null}
      <HowItWorks
        term={(chips[0] ?? "running shoes").toLowerCase()}
        offers={compare?.offers ?? top.items.slice(0, 3)}
      />
    </>
  );
}
