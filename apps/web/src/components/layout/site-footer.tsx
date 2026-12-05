import { Container } from "@/components/layout/container";

export function SiteFooter() {
  return (
    <footer className="border-t border-border bg-surface">
      <Container className="flex flex-col gap-1 py-6 sm:flex-row sm:items-center sm:justify-between sm:gap-6">
        <p className="text-body text-foreground">
          sahi deal · Kathmandu Valley
        </p>
        <p className="text-caption text-muted-foreground">
          Prices are taken from store websites.
        </p>
      </Container>
    </footer>
  );
}
