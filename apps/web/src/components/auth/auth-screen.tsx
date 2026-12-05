import Image from "next/image";

import { AuthBenefits } from "@/components/auth/auth-benefits";

type AuthScreenProps = {
  /** Hero title from lg up. Wrap the italic part in <i> (browser default italic; Fraunces italic is loaded). */
  desktopTitle: React.ReactNode;
  /** Hero title below lg. */
  mobileTitle: React.ReactNode;
  /** The AuthCard. */
  children: React.ReactNode;
};

/** Page body shared by sign-in and sign-up: brand hero plus card (two columns from lg, stacked below). */
export function AuthScreen({
  desktopTitle,
  mobileTitle,
  children,
}: AuthScreenProps) {
  return (
    <div className="flex flex-1 flex-col lg:flex-row lg:items-start lg:gap-16 lg:px-24 lg:py-16">
      <div className="flex flex-col gap-2.5 bg-brand px-4 pt-7 pb-5 lg:flex-1 lg:gap-10 lg:self-stretch lg:justify-between lg:rounded-3xl lg:p-14">
        <div className="flex flex-col gap-2.5 lg:gap-4">
          <p className="text-caption tracking-[0.96px] text-brand-foreground">
            YOUR ACCOUNT
          </p>
          <p className="font-heading text-[26px] leading-[1.2] font-semibold tracking-[-0.39px] text-brand-foreground lg:text-[40px] lg:leading-[1.18] lg:tracking-[-0.6px]">
            <span className="lg:hidden">{mobileTitle}</span>
            <span className="hidden lg:inline">{desktopTitle}</span>
          </p>
          <p className="text-[15px] text-brand-foreground lg:hidden">
            See prices with the cards and wallets you actually hold.
          </p>
          <p className="hidden text-base leading-normal text-brand-foreground lg:block">
            Sahi Deal compares verified offers from registered stores in
            Kathmandu Valley. An account lets us show the price you will
            actually pay.
          </p>
          <AuthBenefits onBrand className="mt-2 hidden lg:flex" />
        </div>
        <div className="relative h-47.5 overflow-hidden rounded-2xl lg:h-80 lg:rounded-[18px]">
          <Image
            src="/auth/lifestyle.webp"
            alt=""
            fill
            preload
            sizes="(min-width: 1024px) 50vw, 100vw"
            className="object-cover"
          />
          {/* Decorative sample data from the design, not a real offer. */}
          <div
            aria-hidden="true"
            className="absolute top-42.5 left-4 hidden w-75 flex-col gap-1 rounded-[14px] bg-surface p-5 shadow-[0_8px_24px_rgba(26,13,13,0.18)] lg:flex"
          >
            <p className="text-[11px] font-medium tracking-[0.66px] text-muted-foreground">
              YOUR BEST PRICE · NABIL VISA
            </p>
            <p className="text-lg font-bold text-foreground">
              Sp Dong shoes, size 42
            </p>
            <p className="flex items-baseline gap-2.5">
              <span className="font-heading text-2xl font-semibold text-brand">
                Rs 4,990
              </span>
              <span className="text-[13px] text-muted-foreground">
                Rs 5,250 without card
              </span>
            </p>
            <p className="text-xs text-muted-foreground">
              Sample data for design.
            </p>
          </div>
        </div>
      </div>
      <div className="flex flex-col gap-5 px-4 py-6 lg:w-120 lg:shrink-0 lg:p-0">
        {children}
        <AuthBenefits className="lg:hidden" />
      </div>
    </div>
  );
}
