"use client"; // Error boundaries must be Client Components.

import { useEffect } from "react";

import { Container } from "@/components/layout/container";
import { Button } from "@/components/ui/button";

export default function Error({
  error,
  retry,
}: {
  error: unknown;
  retry: () => void;
}) {
  useEffect(() => {
    console.error(error);
  }, [error]);

  return (
    <Container className="flex flex-col items-start gap-4 py-section">
      <div className="flex flex-col gap-2" role="alert">
        <h1 className="text-h1">Something went wrong</h1>
        <p className="text-muted-foreground">
          This page could not be loaded. Please try again in a moment.
        </p>
      </div>
      <Button onClick={() => retry()}>Try again</Button>
    </Container>
  );
}
