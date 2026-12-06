import type { Metadata } from "next";
import Image from "next/image";
import Link from "next/link";
import { notFound } from "next/navigation";

import { checkedAt, formatNpr, sourceHost } from "@/components/deals/deal-card";
import { Container } from "@/components/layout/container";
import { buttonVariants } from "@/components/ui/button";
import { getDeal } from "@/lib/deals";
import { cn, dealsHref } from "@/lib/utils";

/** The deal for a route id, or `null` for an id the API would reject or doesn't know. */
async function loadDeal(id: string) {
  const n = Number(id);
  return /^\d+$/.test(id) && n >= 1 && Number.isSafeInteger(n)
    ? getDeal(n)
    : null;
}

export async function generateMetadata({
  params,
}: PageProps<"/deals/[id]">): Promise<Metadata> {
  const deal = await loadDeal((await params).id);
  return { title: deal?.name ?? "Deal not found" };
}

/** Product-Comparison (Figma 2:264): photo, name, best-price panel, store row, footnote. */
export default async function DealPage({ params }: PageProps<"/deals/[id]">) {
  const deal = await loadDeal((await params).id);
  if (!deal) notFound();

  const { store, category } = deal;
  const saving = Number(deal.original_price) - Number(deal.discounted_price);

  return (
    <Container className="flex flex-col gap-6 py-8 lg:py-12">
      <Link
        href={dealsHref({ category: category.slug })}
        className="self-start text-caption text-brand hover:underline"
      >
        <span aria-hidden="true">←</span> {category.name} deals
      </Link>

      <div className="grid gap-8 lg:grid-cols-2 lg:items-start">
        <div className="relative aspect-4/3 overflow-hidden rounded-[14px] border border-border bg-surface lg:aspect-square">
          {deal.image_url ? (
            <Image
              src={deal.image_url}
              alt={deal.name}
              fill
              preload
              sizes="(min-width: 1024px) 50vw, 100vw"
              className="object-contain p-6"
            />
          ) : (
            <div className="flex size-full items-center justify-center bg-brand-light text-caption text-brand">
              No image
            </div>
          )}
        </div>

        <div className="flex flex-col gap-4">
          <span className="self-start rounded-full bg-discount px-2.5 py-1 text-caption text-discount-foreground">
            {Math.round(Number(deal.discount_pct))}% off
          </span>
          <h1 className="text-section-sm sm:text-section">{deal.name}</h1>
          <p className="text-body text-muted-foreground">
            {store.area ? `${store.name} · ${store.area}` : store.name}
          </p>

          <section
            aria-label="Price"
            className="flex flex-col gap-1.5 rounded-[14px] bg-brand p-4 text-brand-foreground"
          >
            <p className="text-caption">Price now</p>
            <p className="font-heading text-h1 tracking-tight">
              {formatNpr(deal.discounted_price)}
            </p>
            <p className="text-caption">
              <span className="sr-only">Was </span>
              <s>{formatNpr(deal.original_price)}</s> · you save{" "}
              {formatNpr(String(saving))}
            </p>
          </section>

          <a
            href={deal.product_url}
            target="_blank"
            rel="noopener noreferrer"
            className={cn(buttonVariants({ size: "lg" }), "w-full")}
          >
            Go to store
            <span className="sr-only"> (opens {store.name} in a new tab)</span>
          </a>

          <section className="flex flex-col gap-3">
            <h2 className="font-sans text-h2">Store</h2>
            <div className="flex items-center gap-3 rounded-xl border border-border bg-surface p-3">
              <div className="flex min-w-0 flex-1 flex-col gap-0.5">
                <p className="text-h2">{store.name}</p>
                <p className="truncate text-caption text-muted-foreground">
                  {store.area
                    ? `${store.area} · ${sourceHost(deal.product_url)}`
                    : sourceHost(deal.product_url)}
                </p>
              </div>
              <p className="text-h2 whitespace-nowrap text-brand">
                {formatNpr(deal.discounted_price)}
              </p>
            </div>
            <p className="text-caption text-muted-foreground">
              Checked{" "}
              <time dateTime={deal.last_seen_at}>
                {checkedAt.format(new Date(deal.last_seen_at))}
              </time>
              . Offers are checked on store websites, and ones we haven&apos;t
              seen recently are hidden.
            </p>
          </section>
        </div>
      </div>
    </Container>
  );
}
