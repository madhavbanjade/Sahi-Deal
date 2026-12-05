import Link from "next/link";

import { Container } from "@/components/layout/container";
import { SiteShell } from "@/components/layout/site-shell";
import { buttonVariants } from "@/components/ui/button";

export default function NotFound() {
  return (
    <SiteShell>
      <Container className="flex flex-col items-start gap-4 py-section">
        <div className="flex flex-col gap-2">
          <h1 className="text-h1">Page not found</h1>
          <p className="text-muted-foreground">
            We could not find the page you were looking for.
          </p>
        </div>
        <Link href="/" className={buttonVariants()}>
          Back to offers
        </Link>
      </Container>
    </SiteShell>
  );
}
