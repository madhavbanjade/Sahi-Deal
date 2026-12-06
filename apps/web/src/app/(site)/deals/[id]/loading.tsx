import { Container } from "@/components/layout/container";

export default function Loading() {
  return (
    <Container className="flex flex-col gap-6 py-8 lg:py-12">
      <div role="status" className="grid gap-8 lg:grid-cols-2 lg:items-start">
        <span className="sr-only">Loading deal…</span>
        <div className="aspect-4/3 rounded-[14px] bg-muted motion-safe:animate-pulse lg:aspect-square" />
        <div
          aria-hidden="true"
          className="flex flex-col gap-4 motion-safe:animate-pulse"
        >
          <div className="h-6 w-16 rounded-full bg-muted" />
          <div className="h-8 w-4/5 rounded bg-muted" />
          <div className="h-5 w-1/2 rounded bg-muted" />
          <div className="h-28 rounded-[14px] bg-muted" />
          <div className="h-11 rounded-xl bg-muted" />
        </div>
      </div>
    </Container>
  );
}
