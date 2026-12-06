import { DealGridSkeleton } from "@/components/deals/deal-grid";
import { Container } from "@/components/layout/container";

export default function Loading() {
  return (
    <Container className="flex flex-col gap-8 py-12">
      <div aria-hidden="true" className="flex flex-col gap-2">
        <div className="h-8 w-48 rounded bg-muted motion-safe:animate-pulse" />
        <div className="h-5 w-64 rounded bg-muted motion-safe:animate-pulse" />
      </div>
      <div className="grid items-start gap-8 lg:grid-cols-[16rem_minmax(0,1fr)]">
        <div
          aria-hidden="true"
          className="h-96 rounded-xl border border-border bg-muted motion-safe:animate-pulse"
        />
        <DealGridSkeleton count={6} className="lg:grid-cols-2 xl:grid-cols-3" />
      </div>
    </Container>
  );
}
