import { Container } from "@/components/layout/container";

export function SiteFooter() {
  return (
    <footer className="border-t">
      <Container className="flex flex-col gap-1 py-6 text-sm text-muted-foreground sm:flex-row sm:justify-between">
        <p>Sahi Deal: current offers from Kathmandu Valley stores.</p>
        <p>Prices come from store websites and may change.</p>
      </Container>
    </footer>
  );
}
