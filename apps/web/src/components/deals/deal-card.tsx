import Image from "next/image";
import Link from "next/link";

import { buttonVariants } from "@/components/ui/button";
import type { Schemas } from "@/lib/api";
import { cn } from "@/lib/utils";

const npr = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 2 });
export const checkedAt = new Intl.DateTimeFormat("en-GB", {
  day: "numeric",
  month: "short",
  hour: "2-digit",
  minute: "2-digit",
  hour12: false,
  timeZone: "Asia/Kathmandu",
});

export function formatNpr(amount: string): string {
  return `Rs ${npr.format(Number(amount))}`;
}

export function sourceHost(url: string): string {
  return new URL(url).hostname.replace(/^www\./, "");
}

const cardClass =
  "flex flex-col overflow-hidden rounded-xl border border-border bg-surface";

/** OfferCard (Figma 2:46): image, discount chip, source site, name, store, prices, last check. */
export function DealCard({ deal }: { deal: Schemas["DealResponse"] }) {
  const { store } = deal;
  return (
    <article className={cardClass}>
      <div className="relative aspect-[4/3] border-b border-border bg-surface sm:aspect-square">
        {deal.image_url ? (
          <Image
            src={deal.image_url}
            alt={deal.name}
            fill
            sizes="(min-width: 1280px) 280px, (min-width: 1024px) 33vw, (min-width: 640px) 50vw, 100vw"
            className="object-contain p-3"
          />
        ) : (
          <div className="flex size-full items-center justify-center bg-muted text-caption text-muted-foreground">
            No image
          </div>
        )}
      </div>
      <div className="flex flex-1 flex-col gap-2 p-4">
        <div className="flex items-center justify-between gap-2">
          <span className="rounded-full bg-discount px-2.5 py-1 text-caption text-discount-foreground">
            {Math.round(Number(deal.discount_pct))}% off
          </span>
          <span className="truncate text-caption text-muted-foreground">
            {sourceHost(deal.product_url)}
          </span>
        </div>
        <h3 className="line-clamp-2 font-sans text-h2">
          <Link
            href={`/deals/${deal.id}`}
            className="rounded-sm hover:text-brand hover:underline focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:outline-none"
          >
            {deal.name}
          </Link>
        </h3>
        <p className="text-body text-muted-foreground">
          {store.area ? `${store.name} · ${store.area}` : store.name}
        </p>
        <p className="flex flex-wrap items-baseline gap-2">
          <span className="sr-only">Now </span>
          <span className="font-heading text-h1 tracking-tight text-brand">
            {formatNpr(deal.discounted_price)}
          </span>
          <span className="sr-only">, was </span>
          <s className="text-caption text-muted-foreground">
            {formatNpr(deal.original_price)}
          </s>
        </p>
        <p className="text-caption text-muted-foreground">
          Checked{" "}
          <time dateTime={deal.last_seen_at}>
            {checkedAt.format(new Date(deal.last_seen_at))}
          </time>
        </p>
        <a
          href={deal.product_url}
          target="_blank"
          rel="noopener noreferrer"
          className={cn(buttonVariants({ size: "lg" }), "mt-auto w-full")}
        >
          Visit store
          <span className="sr-only">: {deal.name} (opens in a new tab)</span>
        </a>
      </div>
    </article>
  );
}

/** Same footprint as `DealCard`, for loading states. */
export function DealCardSkeleton() {
  return (
    <div
      aria-hidden="true"
      className={cn(cardClass, "motion-safe:animate-pulse")}
    >
      <div className="aspect-[4/3] bg-muted sm:aspect-square" />
      <div className="flex flex-col gap-3 p-4">
        <div className="h-6 w-16 rounded-full bg-muted" />
        <div className="h-5 w-4/5 rounded bg-muted" />
        <div className="h-4 w-1/2 rounded bg-muted" />
        <div className="h-8 w-2/5 rounded bg-muted" />
        <div className="h-11 w-full rounded-xl bg-muted" />
      </div>
    </div>
  );
}
