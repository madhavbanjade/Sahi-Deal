import Form from "next/form";
import Link from "next/link";

import type { Schemas } from "@/lib/api";
import { formatNpr, formatPct } from "@/lib/format";

type Deal = Schemas["DealResponse"];
type Store = Schemas["StoreWithCountResponse"];

const endDay = new Intl.DateTimeFormat("en-GB", {
  day: "numeric",
  month: "short",
  timeZone: "Asia/Kathmandu",
});

/** "Ends 12 Dec", or "No end date": a date needs no clock, so the cached hero stays right. */
function endsNote(endsAt: string | null): string {
  return endsAt === null
    ? "No end date"
    : `Ends ${endDay.format(new Date(endsAt))}`;
}

const ink = {
  fill: "none",
  className: "stroke-ink",
  strokeWidth: 2.4,
  strokeLinecap: "round" as const,
  strokeLinejoin: "round" as const,
  filter: "url(#sketchy)",
};

function Twinkle({ delay }: { delay: string }) {
  return (
    <svg viewBox="-12 -12 24 24" width="100%" height="100%">
      <path
        className="twinkle fill-logo-gold stroke-ink"
        strokeWidth={1.4}
        style={{ animationDelay: delay }}
        d="M0 -10 C2 -2 2 -2 10 0 C2 2 2 2 0 10 C-2 2 -2 2 -10 0 C-2 -2 -2 -2 0 -10 Z"
      />
    </svg>
  );
}

/** The hand-drawn cart, gift box, magnifier and sparkles that tilt around the headline (≥1180px). */
function Doodles() {
  const doodle = (
    pos: React.CSSProperties,
    delay: string,
    art: React.ReactNode,
    key: string,
  ) => (
    <div key={key} className="doodle stage absolute" style={pos}>
      <div className="tilt h-full w-full" style={{ animationDelay: delay }}>
        {art}
      </div>
    </div>
  );
  return (
    <>
      <svg width="0" height="0" className="absolute" aria-hidden="true">
        <defs>
          <filter id="sketchy">
            <feTurbulence
              type="fractalNoise"
              baseFrequency="0.035"
              numOctaves={2}
              seed={4}
            />
            <feDisplacementMap in="SourceGraphic" scale="2.6" />
          </filter>
          <pattern
            id="hatch"
            width="6"
            height="6"
            patternUnits="userSpaceOnUse"
            patternTransform="rotate(45)"
          >
            <line
              x1="0"
              y1="0"
              x2="0"
              y2="6"
              className="stroke-ink"
              strokeWidth={1.1}
              opacity={0.35}
            />
          </pattern>
        </defs>
      </svg>
      {doodle(
        { left: "13%", top: "5%", width: 150, height: 118 },
        "0s",
        <svg viewBox="0 0 140 110" width="100%" height="100%">
          <g className="fillin">
            <rect
              x="50"
              y="10"
              width="28"
              height="22"
              transform="rotate(-8 64 21)"
              className="fill-orange"
            />
            <path d="M86 30 V16 H108 V30 Z" className="fill-logo-cream" />
            <path d="M22 30 H128 L116 74 H36 Z" className="fill-logo-gold" />
            <path d="M22 30 H128 L116 74 H36 Z" fill="url(#hatch)" />
          </g>
          <g {...ink}>
            <path
              className="ink"
              d="M4 14 H18 L36 74 H116 M22 30 H128 L116 74"
            />
            <path
              className="ink"
              d="M50 32 L54 74 M70 30 L72 74 M92 30 L90 74 M110 30 L104 74 M26 44 H124 M31 58 H120"
            />
            <path className="ink" d="M36 74 L40 86 H112" />
            <circle className="ink" cx="48" cy="96" r="8" />
            <circle className="ink" cx="104" cy="96" r="8" />
            <path
              className="ink"
              d="M49 32 L46 12 L74 8 L78 28 M86 30 V16 H108 V30 M92 16 C92 7 102 7 102 16"
            />
          </g>
        </svg>,
        "cart",
      )}
      {doodle(
        { right: "13%", top: "6%", width: 120, height: 120 },
        "-3s",
        <svg viewBox="0 0 120 120" width="100%" height="100%">
          <g className="fillin">
            <path
              d="M60 20 L100 40 L60 60 L20 40 Z"
              className="fill-logo-gold"
            />
            <path d="M20 40 L60 60 V100 L20 80 Z" className="fill-orange" />
            <path d="M60 60 L100 40 V80 L60 100 Z" className="fill-rust" />
            <path d="M60 60 L100 40 V80 L60 100 Z" fill="url(#hatch)" />
            <path
              d="M40 30 L80 50 M80 30 L40 50 M40 50 V90 M80 50 V90"
              fill="none"
              className="stroke-logo-cream"
              strokeWidth={6}
            />
          </g>
          <g {...ink}>
            <path
              className="ink"
              d="M60 20 L100 40 L60 60 L20 40 Z M20 40 V80 L60 100 L100 80 V40 M60 60 V100"
            />
            <path
              className="ink"
              d="M60 40 C42 20 30 34 60 40 C90 20 98 34 60 40"
            />
          </g>
        </svg>,
        "gift",
      )}
      {doodle(
        { left: "17%", bottom: 96, width: 96, height: 96 },
        "-1.5s",
        <svg viewBox="0 0 120 120" width="100%" height="100%">
          <g className="fillin">
            <circle cx="48" cy="48" r="30" className="fill-logo-cream" />
            <path
              d="M72 72 L104 104"
              className="stroke-orange"
              strokeWidth={12}
              strokeLinecap="round"
            />
            <text
              x="48"
              y="60"
              textAnchor="middle"
              className="fill-orange font-display text-[34px] font-bold"
            >
              %
            </text>
            <path
              d="M30 38 A20 20 0 0 1 44 26"
              fill="none"
              stroke="#ffffff"
              strokeWidth={4}
              strokeLinecap="round"
            />
          </g>
          <g {...ink}>
            <circle className="ink" cx="48" cy="48" r="30" />
            <circle className="ink" cx="48" cy="48" r="36" />
            <path className="ink" d="M74 74 L108 108" />
          </g>
        </svg>,
        "lens",
      )}
      {doodle(
        { left: "23%", top: "30%", width: 30, height: 30 },
        "0s",
        <Twinkle delay="0s" />,
        "t1",
      )}
      {doodle(
        { right: "22%", top: "26%", width: 38, height: 38 },
        "0s",
        <Twinkle delay="-0.8s" />,
        "t2",
      )}
      {doodle(
        { right: "24%", bottom: 120, width: 26, height: 26 },
        "0s",
        <Twinkle delay="-1.6s" />,
        "t3",
      )}
    </>
  );
}

// [left, top, size, opacity, blur, seconds, delay]: the board's falling coins.
const COINS = [
  ["3%", "12%", 44, 0.95, "none", 11, -2],
  ["11%", "58%", 30, 0.8, "none", 9, -6],
  ["15%", "82%", 26, 0.7, "none", 12, -3],
  ["88%", "16%", 48, 0.95, "none", 10, -5],
  ["94%", "62%", 30, 0.8, "none", 13, -1],
  ["90%", "86%", 24, 0.7, "none", 9, -7],
  ["30%", "22%", 96, 0.1, "blur(7px)", 24, -4],
  ["64%", "52%", 120, 0.08, "blur(9px)", 28, -15],
] as const;

// [left, seconds, delay] of the rising price tags.
const TAG_SLOTS = [
  ["5%", 13, -1],
  ["13%", 15, -8],
  ["80%", 14, -4],
  ["90%", 16, -11],
  ["2%", 17, -13],
  ["86%", 18, -16],
] as const;

// The belt's icon per shop, in turn: [svg path, animation class, corner radius, color class].
const BELT_ICONS = [
  ["M5 8h14l-1 12H6z M9 8a3 3 0 0 1 6 0", "logo-bounce", "10px", "bg-orange"],
  ["M13 2 4 14h7l-1 8 9-12h-7z", "logo-zap", "50%", "bg-sky-ink"],
  [
    "M3 15c0-5 4-8 9-8s9 3 9 8z M7 11c1 1 2 1 3 0 M12 10c1 1 2 1 3 0",
    "logo-wiggle",
    "12px",
    "bg-red",
  ],
  [
    "M12 8a3 3 0 1 1 0 6 3 3 0 0 1 0-6z M12 2v4 M12 16v6 M2 11h4 M18 11h4",
    "logo-spin",
    "50%",
    "bg-peach-ink",
  ],
  [
    "M12 6a2 2 0 1 1 2 2c-1 0-2 1-2 2l9 6H3l9-6",
    "logo-swing",
    "10px",
    "bg-green",
  ],
  [
    "M3 4h3l2 11h11l2-8H7 M9 20h.01 M18 20h.01",
    "logo-bounce",
    "50%",
    "bg-mustard-deep",
  ],
  [
    "M8 2h8a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z M11 18h2",
    "logo-wiggle",
    "12px",
    "bg-ice-ink",
  ],
] as const;

const BADGES = [
  ["bg-peach", "text-peach-ink"],
  ["bg-sky", "text-sky-ink"],
  ["bg-ice", "text-ice-ink"],
] as const;

type Card = {
  initial: string;
  label: string;
  kind: string;
  big: string;
  detail: string;
  note: string;
  badge: string;
  bigInk: string;
};

function CardStack({
  cards,
  className,
  rotate,
  bob,
  delays,
}: {
  cards: Card[];
  className: string;
  rotate: string;
  bob: string;
  delays: string[];
}) {
  return (
    <div
      className={`bob float-card absolute h-[200px] w-[236px] ${className}`}
      style={{ transform: `rotate(${rotate})`, animationDelay: bob }}
    >
      {cards.map((o, i) => (
        <div
          key={o.label + i}
          className="cycle absolute top-0 left-0 w-[236px] rounded-[18px] border border-sand bg-white p-4 text-left shadow-[0_18px_44px_rgba(120,72,10,0.18)]"
          style={{ animationDelay: delays[i] }}
        >
          <div className="flex items-center gap-2">
            <span
              className={`grid h-[30px] w-[30px] flex-none place-items-center rounded-[9px] font-display text-[15px] font-semibold ${o.badge}`}
            >
              {o.initial}
            </span>
            <span className="truncate text-sm font-semibold text-ink">
              {o.label}
            </span>
            <span className="ml-auto flex-none rounded-full bg-mustard-soft px-2 py-0.5 text-[11px] font-semibold text-mustard-deep">
              {o.kind}
            </span>
          </div>
          <div
            className={`mt-3 font-display text-[28px]/[1.05] font-semibold ${o.bigInk}`}
          >
            {o.big}
          </div>
          <div className="mt-1.5 line-clamp-2 text-sm/[1.4] text-muted">
            {o.detail}
          </div>
          <div className="mt-2.5 inline-flex items-center gap-1.5 rounded-full bg-mint px-[9px] py-1 text-xs font-semibold text-green-hi">
            <span className="pulse h-[7px] w-[7px] rounded-full bg-green" />
            {o.note}
          </div>
        </div>
      ))}
    </div>
  );
}

/** Repeats `items` until there are at least `min`, then doubles them for a seamless loop. */
function beltOf<T>(items: T[], min: number): T[] {
  if (items.length === 0) return [];
  const once: T[] = [];
  while (once.length < min) once.push(...items);
  return [...once, ...once];
}

/** "What's cheap today?": animated backdrop with live offers, the search box and popular searches. */
export function Hero({
  popular,
  top,
  stores,
}: {
  popular: string[];
  top: Deal[];
  stores: Store[];
}) {
  const hot = top.slice(0, 3);
  const priced =
    top.slice(3, 6).length === 3 ? top.slice(3, 6) : top.slice(0, 3);
  const discountCards: Card[] = hot.map((d, i) => ({
    initial: d.store.name.charAt(0),
    label: d.store.name,
    kind: d.category.name,
    big: `${formatPct(d.discount_pct)} off`,
    detail: d.name,
    note: endsNote(d.ends_at),
    badge: BADGES[i % 3].join(" "),
    bigInk: "text-orange",
  }));
  const priceCards: Card[] = priced.map((d) => ({
    initial: d.store.name.charAt(0),
    label: d.name,
    kind: "Price check",
    big: formatNpr(d.discounted_price),
    detail: `At ${d.store.name}, was ${formatNpr(d.original_price)}`,
    note: "Live price",
    badge: "bg-mint text-green-hi",
    bigInk: "text-ink",
  }));
  const tags = TAG_SLOTS.map((slot, i) => {
    const d = top[Math.floor(i / 2) % Math.max(top.length, 1)];
    return {
      slot,
      label: d
        ? i % 2 === 0
          ? `-${formatPct(d.discount_pct)}`
          : formatNpr(d.discounted_price)
        : null,
    };
  }).filter((t) => t.label !== null);
  const belt = beltOf(stores, 7);

  return (
    <section className="relative overflow-hidden bg-cream-2 text-ink">
      <div aria-hidden="true" className="pointer-events-none absolute inset-0">
        <Doodles />
        {COINS.map(([x, y, s, o, blur, dur, delay]) => (
          <span
            key={x + y}
            className="coin absolute"
            style={{
              left: x,
              top: y,
              width: s,
              height: s,
              opacity: o,
              filter: blur,
              animationDuration: `${dur}s`,
              animationDelay: `${delay}s`,
            }}
          >
            <svg
              className="flip"
              viewBox="0 0 40 40"
              width="100%"
              height="100%"
              style={{ animationDelay: `${delay}s` }}
            >
              <circle cx="20" cy="20" r="19" className="fill-mustard" />
              <circle
                cx="20"
                cy="20"
                r="14.5"
                fill="none"
                className="stroke-coin-rim"
                strokeWidth={2}
              />
              <text
                x="20"
                y="24.5"
                textAnchor="middle"
                className="fill-mustard-ink font-display text-[12px] font-bold"
              >
                Rs
              </text>
            </svg>
          </span>
        ))}
        {tags.map(({ slot: [x, dur, delay], label }) => (
          <span
            key={x}
            className="floatup absolute bottom-[-56px]"
            style={{
              left: x,
              animationDuration: `${dur}s`,
              animationDelay: `${delay}s`,
            }}
          >
            <span className="relative inline-block rounded-[4px_8px_8px_4px] bg-orange py-[7px] pr-3.5 pl-6 font-display text-base font-bold text-white [clip-path:polygon(14px_0,100%_0,100%_100%,14px_100%,0_50%)]">
              <span className="absolute top-[calc(50%-3px)] left-[9px] h-1.5 w-1.5 rounded-full bg-white" />
              {label}
            </span>
          </span>
        ))}
        {discountCards.length === 3 ? (
          <CardStack
            cards={discountCards}
            className="top-[22%] left-[4%]"
            rotate="-4deg"
            bob="0s"
            delays={["0s", "4s", "8s"]}
          />
        ) : null}
        {priceCards.length === 3 ? (
          <CardStack
            cards={priceCards}
            className="top-[34%] right-[4%]"
            rotate="4deg"
            bob="-2.5s"
            delays={["2s", "6s", "10s"]}
          />
        ) : null}
        {belt.length > 0 ? (
          <div className="absolute inset-x-0 bottom-0 flex h-[70px] items-center overflow-hidden border-t border-sand bg-white">
            <div className="belt flex w-max gap-3.5 pl-3.5">
              {belt.map((s, i) => {
                const [icon, anim, shape, color] =
                  BELT_ICONS[i % BELT_ICONS.length];
                const warm = i % 2 === 0;
                return (
                  <span
                    key={i}
                    className={`inline-flex min-h-11 flex-none items-center gap-2.5 rounded-full border py-0 pr-[18px] pl-1.5 text-sm whitespace-nowrap text-ink ${
                      warm
                        ? "border-mustard-line bg-mustard-soft"
                        : "border-sand bg-white"
                    }`}
                  >
                    <span
                      className={`${anim} grid h-[34px] w-[34px] place-items-center ${color}`}
                      style={{
                        borderRadius: shape,
                        animationDelay: `${-(i % 7) * 0.4}s`,
                      }}
                    >
                      <svg
                        width="18"
                        height="18"
                        viewBox="0 0 24 24"
                        aria-hidden="true"
                      >
                        <path
                          d={icon}
                          fill="none"
                          stroke="#ffffff"
                          strokeWidth={2}
                          strokeLinecap="round"
                          strokeLinejoin="round"
                        />
                      </svg>
                    </span>
                    <b className="font-display text-base font-semibold">
                      {s.name}
                    </b>
                    <span className="text-muted">
                      {s.deal_count} {s.deal_count === 1 ? "offer" : "offers"}{" "}
                      on sale
                    </span>
                    <span className="rounded-full bg-ink px-2 py-0.5 text-xs font-semibold text-white">
                      Live
                    </span>
                  </span>
                );
              })}
            </div>
          </div>
        ) : null}
      </div>
      <div className="relative mx-auto flex max-w-[860px] flex-col items-center px-4 pt-[72px] pb-[148px] text-center sm:px-8">
        <h1 className="rise d1 mt-[26px] mb-0 min-w-0 font-display text-[clamp(44px,6vw,72px)]/none font-medium tracking-[-0.01em] [overflow-wrap:break-word]">
          What&apos;s{" "}
          <span className="relative inline-block text-orange">
            cheap
            <svg
              className="squig absolute bottom-[-14px] left-0 h-[18px] w-full"
              viewBox="0 0 300 20"
              preserveAspectRatio="none"
              aria-hidden="true"
            >
              <path
                d="M4 12 C 40 2, 70 18, 110 9 S 180 2, 220 11 S 280 16, 296 6"
                fill="none"
                className="stroke-mustard"
                strokeWidth={7}
                strokeLinecap="round"
              />
            </svg>
          </span>{" "}
          today?
        </h1>
        <Form
          action="/deals"
          role="search"
          className="rise d3 mt-9 flex w-full max-w-[680px] flex-wrap gap-2 rounded-[14px] border border-sand bg-surface p-2 shadow-[0_10px_30px_rgba(120,72,10,0.12)]"
        >
          <label htmlFor="q" className="sr-only">
            What do you want to buy?
          </label>
          <span className="flex flex-[1_1_260px] items-center gap-2.5 pl-3 text-muted">
            <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true">
              <circle
                cx="11"
                cy="11"
                r="7"
                fill="none"
                stroke="currentColor"
                strokeWidth={2}
              />
              <path
                d="M16.5 16.5L21 21"
                stroke="currentColor"
                strokeWidth={2}
                strokeLinecap="round"
              />
            </svg>
            <input
              id="q"
              name="q"
              type="search"
              maxLength={100}
              placeholder="What do you want to buy? e.g. running shoes"
              className="h-12 min-w-0 flex-1 border-0 bg-transparent text-[17px] text-ink outline-none"
            />
          </span>
          <button
            type="submit"
            className="btn btn-g min-h-[52px] flex-none rounded-[10px] border-0 bg-green px-[26px] font-display text-[17px] font-bold text-white"
          >
            Find best price
          </button>
        </Form>
        {popular.length > 0 ? (
          <div className="rise d4 mt-[22px] flex flex-wrap items-center justify-center gap-2 text-sm">
            <span className="mr-1 text-muted">People search:</span>
            {popular.map((p) => (
              <Link
                key={p}
                href={`/deals?q=${encodeURIComponent(p)}`}
                className="btn inline-flex min-h-9 items-center rounded-full border border-sand-dark bg-white px-3.5 font-medium no-underline"
              >
                {p}
              </Link>
            ))}
          </div>
        ) : null}
      </div>
    </section>
  );
}
