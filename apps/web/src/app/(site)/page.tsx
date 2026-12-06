import { Suspense } from "react";

import { CategoryTiles } from "@/components/home/category-tiles";
import { Hero } from "@/components/home/hero";
import {
  TopDiscounts,
  TopDiscountsHeader,
  TopDiscountsSkeleton,
} from "@/components/home/top-discounts";
import { Container } from "@/components/layout/container";

export default function Home() {
  return (
    <>
      <Hero />
      <Container className="flex flex-col gap-10 pt-10 pb-12 sm:gap-16 sm:pt-12 sm:pb-18">
        <CategoryTiles />
        <section
          aria-labelledby="top-discounts-title"
          className="flex flex-col gap-5"
        >
          <TopDiscountsHeader />
          <Suspense fallback={<TopDiscountsSkeleton />}>
            <TopDiscounts />
          </Suspense>
        </section>
      </Container>
    </>
  );
}
