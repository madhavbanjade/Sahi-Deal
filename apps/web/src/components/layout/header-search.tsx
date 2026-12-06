import Form from "next/form";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

/** Header search: a new search on `/deals?q=` (other filters are dropped). */
export function HeaderSearch() {
  return (
    <Form
      action="/deals"
      role="search"
      aria-label="Site search"
      className="flex w-full max-w-xl items-center gap-1 rounded-xl border border-border bg-background py-1 pr-1 pl-3.5 focus-within:ring-3 focus-within:ring-ring/50"
    >
      <Input
        type="search"
        name="q"
        maxLength={100}
        required
        aria-label="Search deals"
        placeholder="Search deals"
        className="h-auto flex-1 border-0 bg-transparent p-0 focus-visible:ring-0 dark:bg-transparent"
      />
      <Button type="submit">Search</Button>
    </Form>
  );
}
