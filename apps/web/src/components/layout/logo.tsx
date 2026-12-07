import Link from "next/link";

/** The bag logo's "D": a shopping bag whose % tag swings in (`.swing`). Inline SVG so it animates. */
function Bag({ size }: { size: number }) {
  return (
    <svg
      width={Math.round(size * 1.12)}
      height={Math.round(size * 1.3)}
      viewBox="0 0 130 150"
      aria-hidden="true"
      className="-mr-0.5"
    >
      <path
        d="M18 38 H70 C108 38 124 66 124 92 C124 120 106 146 70 146 H18 Z M46 66 H68 C84 66 94 78 94 92 C94 108 84 118 68 118 H46 Z"
        className="fill-logo-gold"
        fillRule="evenodd"
      />
      <path d="M18 38 H36 V146 H18 Z" className="fill-logo-gold-dark" />
      <path d="M18 38 H70 L67 48 H18 Z" className="fill-logo-gold-dark" />
      <path
        d="M44 46 C44 6 82 6 82 46"
        fill="none"
        className="stroke-logo-cream"
        strokeWidth={9}
        strokeLinecap="round"
      />
      <g className="swing">
        <path
          d="M44 46 C30 70 6 92 17 127"
          fill="none"
          className="stroke-logo-cream"
          strokeWidth={4}
          strokeLinecap="round"
        />
        <g transform="rotate(-14 30 128)">
          <path
            d="M8 118 L18 108 H56 V140 H18 Z"
            className="fill-logo-cream stroke-logo-cream"
            strokeWidth={3}
            strokeLinejoin="round"
          />
          <text
            x="37"
            y="131"
            textAnchor="middle"
            className="fill-forest font-logo text-[20px] font-bold"
          >
            %
          </text>
        </g>
      </g>
    </svg>
  );
}

const word =
  "font-logo font-bold leading-none text-logo-gold [text-shadow:0_2px_0_var(--logo-shadow)]";

/** "Sahi" + bag + "eal". `size` is the wordmark's font size in px (34 header, 40 footer). */
export function LogoMark({ size = 34 }: { size?: number }) {
  return (
    <span
      className="flex items-baseline"
      style={{ fontSize: size, gap: size >= 40 ? 10 : 8 }}
    >
      <span aria-hidden="true" className={word}>
        Sahi
      </span>
      <span aria-hidden="true" className="flex items-baseline">
        <Bag size={size} />
        <span className={word}>eal</span>
      </span>
    </span>
  );
}

/** The logo as the home link. */
export function Logo({ size }: { size?: number }) {
  return (
    <Link href="/" aria-label="Sahi Deal home" className="no-underline">
      <LogoMark size={size} />
    </Link>
  );
}
