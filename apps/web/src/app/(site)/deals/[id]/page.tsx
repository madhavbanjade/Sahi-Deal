import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { EndsChip } from "@/components/deals/ends-chip";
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

const cell = "px-5 py-[18px]";
const term = "text-[13px] text-muted";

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

  return (
    <div className="mx-auto max-w-content px-4 pt-6 pb-24 sm:px-8">
      <p className="m-0 text-sm text-muted">
        <Link href="/">Home</Link> <span aria-hidden="true">/</span>{" "}
        <Link href={`/deals?category=${category.slug}`}>{category.name}</Link>{" "}
        <span aria-hidden="true">/</span> {deal.name}
      </p>

      <div className="mt-6 flex flex-wrap items-stretch gap-x-14 gap-y-10">
        <div className="min-w-0 flex-[1_1_440px]">
          <ProductShot
            src={deal.image_url}
            alt={deal.name}
            index={deal.id}
            priority
            sizes="(min-width: 1200px) 560px, 90vw"
            className="h-full min-h-[420px] rounded-2xl"
          />
        </div>

        <div className="flex min-w-0 flex-[1_1_440px] flex-col justify-center">
          <p className="m-0 flex flex-wrap items-center gap-2 text-sm text-muted">
            <span
              aria-hidden="true"
              className="grid h-[26px] w-[26px] place-items-center rounded-full bg-ink font-display text-xs font-semibold text-white"
            >
              {store.name.charAt(0)}
            </span>
            <b className="font-semibold text-ink">{store.name}</b>{" "}
            <span aria-hidden="true">/</span> checked{" "}
            <TimeAgo iso={deal.last_seen_at} />
          </p>
          <h1 className="mt-3 mb-0 font-display text-[clamp(32px,3.4vw,44px)]/[1.08] font-medium tracking-[-0.01em]">
            {deal.name}
          </h1>
          {deal.description ? (
            <p className="mt-2.5 mb-0 max-w-[48ch] leading-[1.6] text-muted">
              {deal.description}
            </p>
          ) : null}

          <dl className="mt-6 mb-0 grid grid-cols-[repeat(auto-fit,minmax(140px,1fr))] overflow-hidden rounded-2xl border border-line bg-white">
            <div className={`${cell} border-r border-line`}>
              <dt className={term}>Offer</dt>
              <dd className="mt-1 mb-0 font-display text-[34px]/none font-semibold text-rust">
                {formatPct(deal.discount_pct)} off
              </dd>
            </div>
            <div className={`${cell} border-r border-line`}>
              <dt className={term}>Price</dt>
              <dd className="mt-1 mb-0">
                <span className="font-display text-[26px]/[1.2] font-semibold tabular-nums">
                  {formatNpr(deal.discounted_price)}
                </span>{" "}
                <s className="text-sm text-muted">
                  {formatNpr(deal.original_price)}
                </s>
              </dd>
            </div>
            <div className={cell}>
              <dt className={term}>Offer ends</dt>
              {deal.ends_at ? (
                <>
                  <dd className="mt-1 mb-0 font-display text-xl/[1.2] font-semibold">
                    {ends}
                  </dd>
                  <dd className="mt-1.5 mb-0">
                    <EndsChip endsAt={deal.ends_at} size="md" />
                  </dd>
                </>
              ) : (
                <dd className="mt-1.5 mb-0">
                  <EndsChip endsAt={null} size="md" />
                </dd>
              )}
            </div>
          </dl>

          <div className="mt-6 flex flex-wrap gap-2.5">
            <a
              href={deal.product_url}
              target="_blank"
              rel="noopener noreferrer"
              className="btn gobtn inline-flex min-h-[54px] flex-[1_1_240px] items-center justify-center gap-2 rounded-xl bg-green px-6 font-display text-[17px] font-semibold text-white no-underline"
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
          <p className="mt-3 mb-0 text-[13px] text-muted">
            You buy on {store.name}&apos;s own website. Check the price there
            before you pay.
          </p>
        </div>
      </div>

      <section
        aria-labelledby="info-title"
        className="mt-16 flex flex-wrap gap-x-14 gap-y-8"
      >
        <div className="max-w-[360px] flex-[1_1_300px]">
          <h2
            id="info-title"
            className="m-0 font-display text-[28px]/[1.1] font-medium"
          >
            Offer details
          </h2>
          <p className="mt-2.5 mb-0 leading-[1.6] text-muted">
            We copy these from the shop&apos;s page each time we check. If
            something looks wrong, tell us and we&apos;ll fix it.
          </p>
          <ReportOffer dealId={deal.id} />
        </div>
        <dl className="m-0 grid flex-[999_1_520px] grid-cols-[minmax(140px,auto)_1fr] border-t-[1.5px] border-ink text-[15px]">
          {facts.map(([k, v]) => (
            <div key={k} className="contents">
              <dt className="border-b border-line py-3.5 pr-6 text-muted">
                {k}
              </dt>
              <dd className="m-0 border-b border-line py-3.5 font-medium">
                {v}
              </dd>
            </div>
          ))}
        </dl>
      </section>

      {similar.length > 0 ? (
        <section aria-labelledby="sim-title" className="mt-[72px]">
          <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
            <h2
              id="sim-title"
              className="m-0 font-display text-[28px] font-medium"
            >
              You might also like
            </h2>
            <Link
              href={`/deals?category=${category.slug}`}
              className="text-[15px] font-semibold text-green"
            >
              See all {category.name.toLowerCase()} offers
            </Link>
          </div>
          <ul className="m-0 grid list-none grid-cols-[repeat(auto-fill,minmax(min(100%,230px),1fr))] gap-5 p-0">
            {similar.map((m, i) => (
              <li key={m.id}>
                <Link
                  href={`/deals/${m.id}`}
                  className="card2 block text-ink no-underline"
                >
                  <span className="relative block">
                    <ProductShot
                      src={m.image_url}
                      alt=""
                      index={i}
                      sizes="(min-width: 1200px) 270px, 45vw"
                      className="aspect-[4/5] rounded-xl"
                    />
                    <span className="absolute top-2.5 left-2.5 rounded-full bg-mustard px-[9px] py-[3px] font-display text-[13px] font-semibold text-mustard-ink">
                      {formatPct(m.discount_pct)} off
                    </span>
                  </span>
                  <span className="mt-2.5 block text-[13px] text-muted">
                    {m.store.name}
                  </span>
                  <span className="nm mt-0.5 block font-medium">{m.name}</span>
                  <span className="mt-1 flex items-baseline gap-2">
                    <span className="font-display text-lg font-semibold tabular-nums">
                      {formatNpr(m.discounted_price)}
                    </span>
                    <s className="text-[13px] text-muted">
                      {formatNpr(m.original_price)}
                    </s>
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      ) : null}
    </div>
  );
}
