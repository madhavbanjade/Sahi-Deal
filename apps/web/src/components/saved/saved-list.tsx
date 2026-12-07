"use client";

import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";

import { daysLeft } from "@/components/deals/ends-chip";
import { EndsChip } from "@/components/deals/ends-chip";
import { ProductShot } from "@/components/deals/product-shot";
import { TimeAgo } from "@/components/deals/time-ago";
import { useSaved } from "@/components/saved/saved-provider";
import { browserApi, type Schemas } from "@/lib/api";
import { formatNpr } from "@/lib/format";

type Item = Schemas["SavedOfferResponse"];

const soon = (s: Item) => {
  if (s.is_ended || !s.offer.ends_at) return false;
  const d = daysLeft(s.offer.ends_at);
  return d >= 0 && d <= 2;
};
const dropped = (s: Item) =>
  !s.is_ended && Number(s.offer.discounted_price) < Number(s.price_at_save);

const TABS = [
  ["all", "All", () => true],
  ["ending", "Ending soon", soon],
  ["dropped", "Price dropped", dropped],
  ["ended", "Ended", (s: Item) => s.is_ended],
] as const;

function move(s: Item): [string, string] {
  if (s.is_ended) return ["Offer ended", "text-muted"];
  const diff = Number(s.offer.discounted_price) - Number(s.price_at_save);
  if (diff < 0)
    return [`Down ${formatNpr(-diff)} since you saved`, "text-green-hi"];
  if (diff > 0) return [`Up ${formatNpr(diff)} since you saved`, "text-red"];
  return ["Same price as when saved", "text-muted"];
}

/** The Saved screen below the breadcrumb: title, totals, tabs and the list. */
export function SavedList({ items: all }: { items: Item[] }) {
  const { ids } = useSaved();
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();
  // Removed rows leave at once; Undo in the toast brings them back.
  const items = ids ? all.filter((s) => ids.has(s.offer.id)) : all;
  const tab = TABS.find(([k]) => k === params.get("tab")) ?? TABS[0];
  const shown = items.filter(tab[2]);
  const active = items.filter((s) => !s.is_ended);
  const ending = items.filter(soon).length;
  const totalNow = active.reduce(
    (a, s) => a + Number(s.offer.discounted_price),
    0,
  );
  const totalSave = active.reduce(
    (a, s) =>
      a + Number(s.offer.original_price) - Number(s.offer.discounted_price),
    0,
  );

  async function signOut() {
    await browserApi.POST("/auth/logout");
    // A full load, so every heart and the saved list forget the old session.
    // eslint-disable-next-line @next/next/no-location-assign-relative-destination
    window.location.assign("/");
  }

  return (
    <>
      <section className="border-b border-sand bg-cream-2">
        <div className="mx-auto max-w-content px-4 pt-9 sm:px-8">
          <div className="flex flex-wrap items-baseline justify-between gap-3">
            <p className="m-0 text-sm text-muted">
              <Link href="/">Home</Link> <span aria-hidden="true">/</span> Saved
              offers
            </p>
            <button
              type="button"
              onClick={signOut}
              className="chipx min-h-8 rounded-lg border-0 bg-transparent px-2 text-sm font-medium text-muted"
            >
              Sign out
            </button>
          </div>
          <div className="mt-3 flex flex-wrap items-end justify-between gap-4">
            <div>
              <h1 className="m-0 font-display text-[clamp(40px,4.6vw,56px)]/[1.05] font-medium tracking-[-0.02em]">
                Saved offers
              </h1>
              <p
                className="mt-2.5 mb-0 text-[17px] text-muted"
                suppressHydrationWarning
              >
                {items.length
                  ? `${items.length} saved ${items.length === 1 ? "offer" : "offers"}${ending ? `, ${ending} end soon` : ""}.`
                  : "No saved offers yet."}
              </p>
            </div>
            {active.length > 0 ? (
              <div className="flex gap-7 pb-1">
                <div>
                  <span className="block text-[13px] text-muted">
                    If you buy all
                  </span>
                  <span className="font-display text-2xl font-semibold tabular-nums">
                    {formatNpr(totalNow)}
                  </span>
                </div>
                <div>
                  <span className="block text-[13px] text-muted">You save</span>
                  <span className="font-display text-2xl font-semibold text-green-hi tabular-nums">
                    {formatNpr(totalSave)}
                  </span>
                </div>
              </div>
            ) : null}
          </div>
          <nav
            aria-label="Filter saved offers"
            className="mt-[26px] flex flex-wrap gap-x-7 gap-y-1"
          >
            {TABS.map(([k, label, fn]) => {
              const on = k === tab[0];
              const qs = new URLSearchParams(params);
              if (k === "all") qs.delete("tab");
              else qs.set("tab", k);
              return (
                <button
                  key={k}
                  type="button"
                  aria-current={on ? "true" : undefined}
                  onClick={() =>
                    router.replace(qs.size ? `${pathname}?${qs}` : pathname, {
                      scroll: false,
                    })
                  }
                  className={`-mb-px min-h-[46px] border-0 border-b-[3px] bg-transparent p-0 text-base font-medium ${
                    on ? "border-ink text-ink" : "border-transparent text-muted"
                  }`}
                >
                  {label}{" "}
                  <span
                    className="text-[13px] text-muted"
                    suppressHydrationWarning
                  >
                    {items.filter(fn).length}
                  </span>
                </button>
              );
            })}
          </nav>
        </div>
      </section>

      <div className="mx-auto max-w-content px-4 pt-2 pb-[88px] sm:px-8">
        <ul className="m-0 list-none p-0">
          {shown.map((s, i) => {
            const o = s.offer;
            const [moveText, moveTone] = move(s);
            return (
              <li
                key={o.id}
                className={`srow grid grid-cols-[88px_minmax(0,1fr)_auto] items-center gap-5 border-b border-line px-2 py-5 max-[560px]:grid-cols-[64px_minmax(0,1fr)] ${
                  s.is_ended ? "opacity-60" : ""
                }`}
              >
                <ProductShot
                  src={o.image_url}
                  alt=""
                  index={i}
                  sizes="88px"
                  className="h-[88px] w-[88px] rounded-xl max-[560px]:h-16 max-[560px]:w-16"
                />
                <span className="min-w-0">
                  <span className="block text-[13px] text-muted">
                    {o.store.name}, saved <TimeAgo iso={s.saved_at} />
                  </span>
                  <Link
                    href={`/deals/${o.id}`}
                    className="mt-0.5 block font-display text-xl/[1.2] font-medium text-ink no-underline"
                  >
                    {o.name}
                  </Link>
                  <span className="mt-2 flex flex-wrap items-center gap-x-3.5 gap-y-2">
                    <span>
                      <span className="font-display text-[19px] font-semibold tabular-nums">
                        {formatNpr(o.discounted_price)}
                      </span>{" "}
                      <s className="text-[13px] text-muted">
                        {formatNpr(o.original_price)}
                      </s>
                    </span>
                    <span className={`text-[13px] font-semibold ${moveTone}`}>
                      {moveText}
                    </span>
                    {s.is_ended ? (
                      <span className="rounded-full bg-stone px-2.5 py-[3px] text-xs font-semibold text-muted">
                        Ended
                      </span>
                    ) : (
                      <EndsChip endsAt={o.ends_at} />
                    )}
                  </span>
                </span>
                <span className="flex items-center gap-2 max-[560px]:col-start-2">
                  {s.is_ended ? (
                    <Link
                      href={`/deals?category=${o.category.slug}`}
                      className="btn ghost inline-flex min-h-[42px] items-center rounded-[10px] border border-ink bg-transparent px-4 font-display text-[15px] font-semibold whitespace-nowrap text-ink no-underline"
                    >
                      Find similar
                    </Link>
                  ) : (
                    <a
                      href={o.product_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="btn gobtn inline-flex min-h-[42px] items-center rounded-[10px] border border-green bg-green px-4 font-display text-[15px] font-semibold whitespace-nowrap text-white no-underline"
                    >
                      Go to store
                      <span className="sr-only">: {o.store.name}</span>
                    </a>
                  )}
                  <RemoveButton deal={o} />
                </span>
              </li>
            );
          })}
        </ul>
        {shown.length === 0 ? (
          <div className="mt-8 rounded-[18px] border-[1.5px] border-dashed border-empty-line px-6 py-12 text-center">
            <svg
              width="40"
              height="40"
              viewBox="0 0 24 24"
              aria-hidden="true"
              className="mx-auto block text-rust"
            >
              <path
                d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"
                fill="none"
                stroke="currentColor"
                strokeWidth={1.8}
                strokeLinejoin="round"
              />
            </svg>
            <h2 className="mt-3 mb-0 font-display text-2xl font-medium">
              {items.length === 0
                ? "Nothing saved yet"
                : "Nothing here right now"}
            </h2>
            <p className="mx-auto mt-2 mb-0 max-w-[40ch] leading-[1.55] text-muted">
              Tap the heart on any offer to keep it here. We&apos;ll show you
              when its price changes or it&apos;s about to end.
            </p>
            <Link
              href="/deals"
              className="btn gobtn mt-[18px] inline-flex min-h-12 items-center rounded-xl bg-green px-[22px] font-display text-base font-semibold text-white no-underline"
            >
              Browse all deals
            </Link>
          </div>
        ) : null}
      </div>
    </>
  );
}

function RemoveButton({ deal }: { deal: { id: number; name: string } }) {
  const { toggle } = useSaved();
  return (
    <button
      type="button"
      aria-label={`Remove ${deal.name}`}
      onClick={() => toggle(deal)}
      className="xbtn grid h-10 w-10 place-items-center rounded-[10px] border-0 bg-transparent text-muted"
    >
      <svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true">
        <path
          d="M6 6l12 12M18 6L6 18"
          stroke="currentColor"
          strokeWidth={2.2}
          strokeLinecap="round"
        />
      </svg>
    </button>
  );
}
