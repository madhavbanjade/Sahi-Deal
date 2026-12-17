"use client";

import { useEffect, useState } from "react";

import { formatNpr } from "@/lib/format";

/**
 * A sale price that falls from the old price to the new one once, after `delay` ms.
 * The server renders the final price, so it reads right without script or with reduced motion.
 */
export function FallingPrice({
  from,
  to,
  delay = 0,
}: {
  from: string | number;
  to: string | number;
  delay?: number;
}) {
  const end = Number(to);
  const [shown, setShown] = useState(end);

  useEffect(() => {
    const start = Number(from);
    if (
      !(start > end) ||
      window.matchMedia("(prefers-reduced-motion: reduce)").matches
    )
      return;
    // Hold the server's final price until the fall starts, so it never sits on the old one.
    let raf = 0;
    let t0 = 0;
    const step = (now: number) => {
      t0 ||= now;
      const t = Math.min(1, (now - t0) / 900);
      const k = 1 - Math.pow(1 - t, 4);
      setShown(t < 1 ? Math.round(start - (start - end) * k) : end);
      if (t < 1) raf = requestAnimationFrame(step);
    };
    const timer = setTimeout(() => (raf = requestAnimationFrame(step)), delay);
    return () => {
      clearTimeout(timer);
      cancelAnimationFrame(raf);
    };
  }, [from, end, delay]);

  return (
    <>
      <span aria-hidden="true" suppressHydrationWarning>
        {formatNpr(shown)}
      </span>
      <span className="sr-only">{formatNpr(end)}</span>
    </>
  );
}
