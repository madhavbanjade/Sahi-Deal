import Link from "next/link";

import { Container } from "@/components/layout/container";
import { buttonVariants } from "@/components/ui/button";

export default function DealNotFound() {
  return (
    <Container className="flex flex-col items-start gap-4 py-section">
      <div className="flex flex-col gap-2">
        <h1 className="text-h1">Deal not found</h1>
        <p className="text-muted-foreground">
          This offer has ended or was never listed. Prices change often, so take
          a look at what is on discount now.
        </p>
      </div>
      <Link href="/deals" className={buttonVariants()}>
        See all deals
      </Link>
    </Container>
  );
}
