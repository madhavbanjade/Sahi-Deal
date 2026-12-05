import Image from "next/image";

import { GoogleButton, OrDivider } from "@/components/auth/auth-coming-soon";
import { AuthTabs, type AuthTab } from "@/components/auth/auth-tabs";

type AuthCardProps = {
  title: string;
  description: string;
  current: AuthTab;
  /** Switch row text under the form ("New to sahi deal?" + link). */
  footer: React.ReactNode;
  children: React.ReactNode;
};

/** The sign-in / sign-up card: heading, tabs, form, switch row and privacy note. */
export function AuthCard({
  title,
  description,
  current,
  footer,
  children,
}: AuthCardProps) {
  return (
    <div className="flex flex-col gap-5 rounded-2xl border border-border bg-surface p-5 lg:p-10">
      <div className="flex flex-col gap-1.5">
        <h1 className="text-2xl leading-tight font-semibold lg:text-[28px] lg:tracking-[-0.42px]">
          {title}
        </h1>
        <p className="text-[15px] text-muted-foreground">{description}</p>
      </div>
      <AuthTabs current={current} />
      <div className="flex flex-col gap-5">
        <GoogleButton />
        <OrDivider />
      </div>
      {children}
      <div className="flex flex-wrap justify-center gap-x-1.5 text-sm text-muted-foreground">
        {footer}
      </div>
      <div className="flex items-start gap-2 rounded-[10px] bg-brand-light p-3 text-[13px] text-foreground">
        <Image
          src="/auth/lock.svg"
          alt=""
          width={18}
          height={18}
          className="shrink-0"
        />
        <p>
          We never ask for card numbers or PINs. Only the card name is saved.
        </p>
      </div>
    </div>
  );
}
