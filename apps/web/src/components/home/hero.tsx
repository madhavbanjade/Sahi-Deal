import Form from "next/form";
import Image from "next/image";
import Link from "next/link";

import { Container } from "@/components/layout/container";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { CATEGORIES, type CategorySlug } from "@/lib/deals";

const photoClass = "relative overflow-hidden rounded-[20px] bg-muted";

/** Hero (Figma 24:578 / 24:710): pill, headline, copy, search, popular categories, photo collage. */
export function Hero() {
  return (
    <section className="bg-background">
      <Container className="flex flex-col gap-7 pt-8 pb-10 lg:flex-row lg:items-center lg:gap-16 lg:pt-18 lg:pb-16">
        <div className="flex min-w-0 flex-1 flex-col items-start gap-4 lg:gap-6">
          <p className="inline-flex items-center gap-2 rounded-full bg-brand-light px-3 py-1.5 text-caption font-semibold text-brand">
            <Image src="/home/dot.svg" alt="" width={8} height={8} />
            Checked every few hours · Kathmandu Valley
          </p>
          <h1 className="text-hero-sm lg:text-hero">
            Verified offers,
            <br />
            one <em className="text-brand">clear price</em>.
          </h1>
          <p className="text-lead-sm text-muted-foreground lg:text-lead">
            We compare discounts from Kathmandu Valley stores and hide offers we
            haven&apos;t seen recently. The price you compare is the price on
            the store&apos;s site.
          </p>
          <Form
            action="/deals"
            role="search"
            className="flex w-full items-center gap-2 rounded-[14px] border border-border bg-surface py-1.5 pr-1.5 pl-4 shadow-raised focus-within:ring-3 focus-within:ring-ring/50"
          >
            <Input
              type="search"
              name="q"
              maxLength={100}
              aria-label="Search deals"
              placeholder="Search a product, e.g. momo or earbuds"
              className="h-auto flex-1 border-0 bg-transparent p-0 focus-visible:ring-0"
            />
            <Button type="submit" size="lg">
              Search
            </Button>
          </Form>
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-body text-muted-foreground">Popular:</span>
            {(Object.keys(CATEGORIES) as CategorySlug[]).map((slug) => (
              <Link
                key={slug}
                href={`/deals?category=${slug}`}
                className="rounded-full border border-border bg-surface px-3.5 py-2 text-caption hover:bg-muted focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:outline-none"
              >
                {CATEGORIES[slug].name}
              </Link>
            ))}
          </div>
        </div>

        {/* Decorative collage. The design's price tags are sample data, so they are left out. */}
        <div
          aria-hidden="true"
          className="flex flex-col gap-3 sm:flex-row sm:gap-4 lg:shrink-0"
        >
          <div className={`${photoClass} h-75 sm:h-115 sm:w-85 sm:shrink-0`}>
            <Image
              src="/home/shoes.webp"
              alt=""
              fill
              priority
              sizes="(min-width: 640px) 340px, 100vw"
              className="object-cover"
            />
          </div>
          <div className="grid grid-cols-2 gap-4 sm:flex sm:w-55 sm:flex-col">
            <div className={`${photoClass} aspect-square sm:h-55.5`}>
              <Image
                src="/home/momo.webp"
                alt=""
                fill
                sizes="220px"
                className="object-cover"
              />
            </div>
            <div className={`${photoClass} aspect-square sm:h-55.5`}>
              <Image
                src="/home/earbuds.webp"
                alt=""
                fill
                sizes="220px"
                className="object-cover"
              />
            </div>
          </div>
        </div>
      </Container>
    </section>
  );
}
