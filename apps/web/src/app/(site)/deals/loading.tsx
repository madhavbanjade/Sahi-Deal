import { DealGridSkeleton } from "@/components/deals/deal-grid";
import { Container } from "@/components/layout/container";

export default function Loading() {
  return (
    <Container className="flex flex-col gap-8 py-12">
      <div aria-hidden="true" className="flex flex-col gap-2">
        <div className="h-8 w-48 rounded bg-muted motion-safe:animate-pulse" />
        <div className="h-5 w-64 rounded bg-muted motion-safe:animate-pulse" />
      </div>
      <DealGridSkeleton count={8} />
    </Container>
  );
}
