import Link from "next/link";

import { DealCard, DealCardSkeleton } from "@/components/deals/deal-card";
import { buttonVariants } from "@/components/ui/button";
import type { Schemas } from "@/lib/api";
import { cn } from "@/lib/utils";

const gridClass = "grid gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4";

export function DealGrid({
  deals,
  className,
}: {
  deals: Schemas["DealResponse"][];
  className?: string;
}) {
  return (
    <ul className={cn(gridClass, className)}>
      {deals.map((deal) => (
        <li key={deal.id} className="flex">
          <DealCard deal={deal} />
        </li>
      ))}
    </ul>
  );
}

export function DealGridSkeleton({
  count,
  className,
}: {
  count: number;
  className?: string;
}) {
  return (
    <div role="status" className={cn(gridClass, className)}>
      <span className="sr-only">Loading deals…</span>
      {Array.from({ length: count }, (_, i) => (
        <DealCardSkeleton key={i} />
      ))}
    </div>
  );
}

export function EmptyState({
  title,
  children,
  action,
}: {
  title: string;
  children: React.ReactNode;
  action?: { href: string; label: string };
}) {
  return (
    <div className="flex flex-col items-center gap-2 rounded-xl border border-dashed border-border bg-surface px-6 py-16 text-center">
      <h2 className="text-h1">{title}</h2>
      <p className="max-w-prose text-body text-muted-foreground">{children}</p>
      {action ? (
        <Link
          href={action.href}
          className={cn(
            buttonVariants({ variant: "outline", size: "lg" }),
            "mt-4",
          )}
        >
          {action.label}
        </Link>
      ) : null}
    </div>
  );
}
