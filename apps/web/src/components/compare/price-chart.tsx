"use client";

import { useState } from "react";

import type { Schemas } from "@/lib/api";
import { formatNpr } from "@/lib/format";

const X0 = 44;
const W = 308;
const Y0 = 170;
const H = 160;
const DAY = 86_400_000;

function short(v: number): string {
  return v >= 1000 ? `${(v / 1000).toFixed(1)}k` : String(Math.round(v));
}

function ago(n: number): string {
  return n === 0 ? "today" : n === 1 ? "1 day ago" : `${n} days ago`;
}

/** "Lowest price, last 30 days": the daily lowest as a line, with a hover tooltip. */
export function PriceChart({ points }: { points: Schemas["PricePoint"][] }) {
  const [hover, setHover] = useState<number | null>(null);
  const prices = points.map((p) => Number(p.price));
  const last = Date.parse(points.at(-1)!.day);
  const back = points.map((p) => Math.round((last - Date.parse(p.day)) / DAY));
  const span = Math.max(back[0] ?? 0, 1);
  const min = Math.min(...prices);
  const max = Math.max(...prices);
  const pad = Math.max((max - min) * 0.25, max * 0.05);
  const lo = Math.max(0, min - pad);
  const hi = max + pad;
  const xAt = (i: number) => X0 + (W * (span - back[i]!)) / span;
  const yAt = (v: number) => Y0 - ((v - lo) / (hi - lo)) * H;
  const line = prices
    .map((v, i) => `${i ? "L" : "M"}${xAt(i).toFixed(1)} ${yAt(v).toFixed(1)}`)
    .join(" ");
  const lowI = prices.indexOf(min);
  const grid = [0.15, 0.5, 0.85].map((t) => lo + (hi - lo) * t);
  const today = prices.at(-1)!;

  function onMove(e: React.MouseEvent<SVGRectElement>) {
    const r = e.currentTarget.getBoundingClientRect();
    const x = X0 + ((e.clientX - r.left) / r.width) * W;
    let best = 0;
    for (let i = 1; i < prices.length; i++) {
      if (Math.abs(xAt(i) - x) < Math.abs(xAt(best) - x)) best = i;
    }
    setHover(best);
  }

  return (
    <>
      <div className="relative mt-3.5">
        <svg
          viewBox="0 0 360 200"
          width="100%"
          role="img"
          aria-label={`Lowest price over the last ${span} days, between ${formatNpr(min)} and ${formatNpr(max)}. Today ${formatNpr(today)}.`}
          className="block overflow-visible"
        >
          {grid.map((v) => (
            <g key={v}>
              <line
                x1={X0}
                x2={X0 + W}
                y1={yAt(v)}
                y2={yAt(v)}
                stroke="var(--stone)"
                strokeWidth={1}
              />
              <text
                x={38}
                y={yAt(v) + 4}
                textAnchor="end"
                className="fill-muted text-[11px]"
              >
                {short(v)}
              </text>
            </g>
          ))}
          <path
            d={line}
            fill="none"
            stroke="var(--green)"
            strokeWidth={2}
            strokeLinejoin="round"
            strokeLinecap="round"
          />
          <circle
            cx={xAt(lowI)}
            cy={yAt(min)}
            r={4.5}
            fill="var(--green)"
            stroke="var(--surface)"
            strokeWidth={2}
          />
          <text
            x={xAt(lowI)}
            y={yAt(min) + 18}
            textAnchor="middle"
            className="fill-ink text-[11px] font-semibold"
          >
            Lowest {formatNpr(min)}
          </text>
          {hover !== null ? (
            <>
              <line
                x1={xAt(hover)}
                x2={xAt(hover)}
                y1={10}
                y2={172}
                stroke="var(--ink)"
                strokeWidth={1}
                strokeDasharray="3 3"
              />
              <circle
                cx={xAt(hover)}
                cy={yAt(prices[hover]!)}
                r={5}
                fill="var(--green)"
                stroke="var(--surface)"
                strokeWidth={2}
              />
            </>
          ) : null}
          <text x={X0} y={194} className="fill-muted text-[11px]">
            {ago(span)}
          </text>
          {span >= 4 ? (
            <text
              x={X0 + W / 2}
              y={194}
              textAnchor="middle"
              className="fill-muted text-[11px]"
            >
              {ago(Math.round(span / 2))}
            </text>
          ) : null}
          <text
            x={X0 + W}
            y={194}
            textAnchor="end"
            className="fill-muted text-[11px]"
          >
            Today
          </text>
          <rect
            x={X0}
            y={0}
            width={W}
            height={180}
            fill="transparent"
            className="cursor-crosshair"
            onMouseMove={onMove}
            onMouseLeave={() => setHover(null)}
          />
        </svg>
        {hover !== null ? (
          <div
            className="pointer-events-none absolute -top-1.5 -translate-x-1/2 rounded-lg bg-ink px-2.5 py-1.5 text-[13px] whitespace-nowrap text-surface"
            style={{ left: `${(xAt(hover) / 360) * 100}%` }}
          >
            <b className="font-semibold">{formatNpr(prices[hover]!)}</b>{" "}
            <span className="text-tip-muted">{ago(back[hover]!)}</span>
          </div>
        ) : null}
      </div>
      <p className="mt-3 mb-0 text-sm/normal text-muted">
        Today&apos;s lowest is{" "}
        <b className="font-semibold text-ink">{formatNpr(today)}</b>
        {today > min
          ? `, ${formatNpr(today - min)} above the ${span}-day low.`
          : `, the lowest in ${span} days.`}
      </p>
    </>
  );
}
