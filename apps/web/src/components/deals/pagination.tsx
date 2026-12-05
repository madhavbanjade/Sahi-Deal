import Link from "next/link";

import { buttonVariants } from "@/components/ui/button";
import { cn } from "@/lib/utils";

type PaginationProps = {
  page: number;
  totalPages: number;
  /** The current search params, so other filters survive a page change. */
  params: Record<string, string>;
};

function pageHref(params: Record<string, string>, page: number): string {
  const search = new URLSearchParams(params);
  if (page > 1) search.set("page", String(page));
  else search.delete("page");
  const qs = search.toString();
  return qs ? `/deals?${qs}` : "/deals";
}

const linkClass = cn(buttonVariants({ variant: "outline", size: "lg" }));

export function Pagination({ page, totalPages, params }: PaginationProps) {
  if (totalPages <= 1) return null;
  return (
    <nav
      aria-label="Pagination"
      className="flex items-center justify-between gap-4"
    >
      {page > 1 ? (
        <Link href={pageHref(params, page - 1)} className={linkClass}>
          Previous
        </Link>
      ) : (
        <span aria-hidden="true" />
      )}
      <p className="text-body text-muted-foreground">
        Page {page} of {totalPages}
      </p>
      {page < totalPages ? (
        <Link href={pageHref(params, page + 1)} className={linkClass}>
          Next
        </Link>
      ) : (
        <span aria-hidden="true" />
      )}
    </nav>
  );
}
