import Image from "next/image";

import { cn } from "@/lib/utils";

const BENEFITS = [
  "Tick the cards and wallets you hold and see your real best price",
  "Share an offer you found. Our team checks it before it goes live",
  "Only registered stores, only offers with a known end date",
];

/** The three benefit lines. `onBrand`: white text and check on the brand hero (desktop); otherwise muted, below the card (mobile). */
export function AuthBenefits({
  onBrand,
  className,
}: {
  onBrand?: boolean;
  className?: string;
}) {
  return (
    <ul
      className={cn(
        "flex flex-col list-none",
        onBrand ? "gap-3.5" : "gap-3",
        className,
      )}
    >
      {BENEFITS.map((text) => (
        <li
          key={text}
          className={cn(
            "flex items-start gap-3",
            onBrand
              ? "text-[15px] text-brand-foreground"
              : "gap-2.5 text-sm text-muted-foreground",
          )}
        >
          <Image
            src={onBrand ? "/auth/check-on-brand.svg" : "/auth/check.svg"}
            alt=""
            width={onBrand ? 20 : 18}
            height={onBrand ? 20 : 18}
            className="shrink-0"
          />
          <span>{text}</span>
        </li>
      ))}
    </ul>
  );
}
