import { cn } from "@/lib/utils";

/** Centered, max-width page column with responsive side padding. */
export function Container({
  className,
  ...props
}: React.ComponentProps<"div">) {
  return (
    <div
      className={cn(
        "mx-auto w-full max-w-content px-4 sm:px-6 lg:px-8",
        className,
      )}
      {...props}
    />
  );
}
