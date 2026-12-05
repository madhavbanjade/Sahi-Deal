import { Suspense } from "react";

import { ApiStatus, ApiStatusSkeleton } from "@/components/api-status";
import { Container } from "@/components/layout/container";

export default function Home() {
  return (
    <Container className="flex flex-col items-start gap-6 py-section">
      <div className="flex flex-col gap-2">
        <h1 className="text-h1">Sahi Deal</h1>
        <p className="max-w-prose text-muted-foreground">
          Cheapest current offers on clothing, food and electronics from
          Kathmandu Valley stores.
        </p>
      </div>
      {/* Uncached request-time read: the fallback ships in the static shell. */}
      <Suspense fallback={<ApiStatusSkeleton />}>
        <ApiStatus />
      </Suspense>
    </Container>
  );
}
