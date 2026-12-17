import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { EndsChip } from "@/components/deals/ends-chip";
import { DealCard, Rating, saving } from "@/components/deals/deal-card";
import { FallingPrice } from "@/components/deals/price-tag";
import { ProductShot } from "@/components/deals/product-shot";
import { TimeAgo } from "@/components/deals/time-ago";
import { ReportOffer } from "@/components/detail/report-offer";
import { SaveButton } from "@/components/detail/save-button";
import { getDeal, getSimilar } from "@/lib/deals";
import { formatNpr, formatPct, sourceHost } from "@/lib/format";

import Loading from "./loading";

/** The deal for a route id, or `null` for an id the API would reject or doesn't know. */
async function loadDeal(id: string) {
  const n = Number(id);
  return /^\d+$/.test(id) && n >= 1 && Number.isSafeInteger(n)
    ? getDeal(n)
    : null;
}

const endDate = new Intl.DateTimeFormat("en-GB", {
  day: "numeric",
  month: "long",
  year: "numeric",
  timeZone: "Asia/Kathmandu",
});

export async function generateMetadata({
  params,
}: PageProps<"/deals/[id]">): Promise<Metadata> {
  const deal = await loadDeal((await params).id);
  return { title: deal?.name ?? "Offer not found" };
}

export default function DealPage({ params }: PageProps<"/deals/[id]">) {
  return (
    <Suspense fallback={<Loading />}>
      <Deal params={params} />
    </Suspense>
  );
}

async function Deal({ params }: Pick<PageProps<"/deals/[id]">, "params">) {
  const deal = await loadDeal((await params).id);
  if (!deal) notFound();
  const similar = await getSimilar(deal.id);
  const { store, category } = deal;
  const ends = deal.ends_at
    ? endDate.format(new Date(deal.ends_at))
    : "No end date";

  const facts: [string, React.ReactNode][] = [
    ["Shop", store.name],
    ["Source", sourceHost(deal.product_url)],
    ["Offer ends", ends],
    ["Last checked", <TimeAgo key="t" iso={deal.last_seen_at} />],
    ...Object.entries(deal.details ?? {}),
  ];

  const save = saving(deal);
  // Shop titles run long ("… | IPX7 | 3 Speed …"): the head steps down so the buy box stays whole.
  const long = deal.name.length > 70;

  return (
    <div className="mx-auto max-w-content px-4 pt-6 pb-24 sm:px-8 lg:px-16">
      <nav aria-label="Breadcrumb" className="m-0 truncate text-sm text-muted">
        <Link href="/" className="ulink no-underline">
          Home
        </Link>{" "}
        <span aria-hidden="true">/</span>{" "}
        <Link
          href={`/deals?category=${category.slug}`}
          className="ulink no-underline"
        >
          {category.name}
        </Link>{" "}
        <span aria-hidden="true">/</span> {deal.name}
      </nav>

      <div className="mt-6 grid items-start gap-x-16 gap-y-10 lg:grid-cols-[minmax(0,6fr)_minmax(0,5fr)]">
        <div className="min-w-0 lg:sticky lg:top-24">
          <ProductShot
            src={deal.image_url}
            alt={deal.name}
            index={deal.id}
            priority
            sizes="(min-width: 1024px) 640px, 90vw"
            className="rounded-3xl"
          />
        </div>

        <div className="flex min-w-0 flex-col">
          <p className="m-0 flex flex-wrap items-center gap-2 text-sm text-muted">
            <span
              aria-hidden="true"
              className="grid h-7 w-7 place-items-center rounded-full bg-ink font-display text-sm font-semibold text-surface"
            >
              {store.name.charAt(0)}
            </span>
            <span>
              <b className="font-semibold text-ink">{store.name}</b>, checked{" "}
              <TimeAgo iso={deal.last_seen_at} />
            </span>
          </p>
          <h1
            className={`mt-4 mb-0 font-display font-medium tracking-[-0.025em] ${
              long
                ? "text-[clamp(1.5rem,1.15rem+1vw,2.125rem)]/[1.15]"
                : "text-[clamp(2rem,1.4rem+2vw,3.25rem)]/[1.05]"
            }`}
          >
            {deal.name}
          </h1>
          <div className="mt-3">
            <Rating deal={deal} />
          </div>
          {deal.description ? (
            <p className="mt-3 mb-0 line-clamp-4 max-w-[56ch] leading-[1.6] text-muted">
              {deal.description}
            </p>
          ) : null}

          <section
            aria-label="Price"
            className="mt-7 rounded-3xl bg-paper-2 p-6 sm:p-7"
          >
            <p className="m-0 text-lg text-muted tabular-nums">
              <span className="strike-draw">
                {formatNpr(deal.original_price)}
              </span>
              <span className="sr-only"> before, now</span>
            </p>
            <p className="m-0 flex flex-wrap items-center gap-x-4 gap-y-2">
              <span className="font-display text-[clamp(3rem,2.2rem+2.6vw,4.5rem)]/none font-semibold tracking-[-0.04em] tabular-nums">
                <FallingPrice
                  from={deal.original_price}
                  to={deal.discounted_price}
                  delay={200}
                />
              </span>
              <span className="rounded-lg bg-rust px-2 py-1 font-display text-lg font-semibold text-surface tabular-nums">
                {formatPct(deal.discount_pct)} off
              </span>
            </p>
            {save ? (
              <p className="mt-2 mb-0 font-medium text-green-hi tabular-nums">
                You save {save}
              </p>
            ) : null}
            <p className="mt-5 mb-0 flex flex-wrap items-center gap-3 border-t border-line pt-4 text-[15px]">
              <span className="text-muted">Offer ends</span>
              {deal.ends_at ? (
                <span className="font-semibold">{ends}</span>
              ) : null}
              <EndsChip endsAt={deal.ends_at} size="md" />
            </p>
          </section>

          <div className="mt-5 flex flex-wrap gap-2.5">
            <a
              href={deal.product_url}
              target="_blank"
              rel="noopener noreferrer"
              className="btn gobtn inline-flex min-h-14 flex-[1_1_240px] items-center justify-center gap-2 rounded-2xl bg-green px-6 font-display text-[17px] font-semibold text-surface no-underline"
            >
              Go to {store.name}
              <svg
                width="18"
                height="18"
                viewBox="0 0 24 24"
                aria-hidden="true"
              >
                <path
                  d="M7 17L17 7M9 7h8v8"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth={2}
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
              <span className="sr-only">(opens the shop&apos;s website)</span>
            </a>
            <SaveButton deal={deal} />
          </div>
          <p className="mt-3 mb-0 text-sm text-muted">
            You buy on {store.name}&apos;s own website. Check the price there
            before you pay.
          </p>
        </div>
      </div>

      <section
        aria-labelledby="info-title"
        className="mt-24 grid gap-x-16 gap-y-8 border-t border-line pt-12 lg:grid-cols-[minmax(0,4fr)_minmax(0,8fr)]"
      >
        <div className="min-w-0">
          <h2
            id="info-title"
            className="m-0 font-display text-section font-medium"
          >
            Offer details
          </h2>
          <p className="mt-2.5 mb-0 leading-[1.6] text-muted">
            We copy these from the shop&apos;s page each time we check. If
            something looks wrong, tell us and we&apos;ll fix it.
          </p>
          <ReportOffer dealId={deal.id} />
        </div>
        <dl className="m-0 grid min-w-0 grid-cols-[minmax(120px,auto)_minmax(0,1fr)] border-t-[1.5px] border-ink text-base">
          {facts.map(([k, v]) => (
            <div key={k} className="contents">
              <dt className="border-b border-line py-3.5 pr-6 text-muted">
                {k}
              </dt>
              <dd className="m-0 border-b border-line py-3.5 font-medium [overflow-wrap:anywhere]">
                {v}
              </dd>
            </div>
          ))}
        </dl>
      </section>

      {similar.length > 0 ? (
        <section aria-labelledby="sim-title" className="mt-24">
          <div className="mb-10 flex flex-wrap items-end justify-between gap-3">
            <h2
              id="sim-title"
              className="m-0 font-display text-section font-medium"
            >
              You might also like
            </h2>
            <Link
              href={`/deals?category=${category.slug}`}
              className="ulink font-display text-base font-semibold text-green-hi no-underline"
            >
              See all {category.name.toLowerCase()} offers
            </Link>
          </div>
          <ul className="m-0 grid list-none grid-cols-[repeat(auto-fill,minmax(min(100%,230px),1fr))] gap-5 p-0">
            {similar.map((m, i) => (
              <DealCard key={m.id} deal={m} index={i} />
            ))}
          </ul>
        </section>
      ) : null}
    </div>
  );
}
