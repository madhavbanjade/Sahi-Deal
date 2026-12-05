/** Suspense fallback for `AuthStatus`: same height as the buttons so the header doesn't shift. */
export function AuthStatusSkeleton() {
  return (
    <div aria-hidden="true" className="flex items-center gap-2">
      <div className="h-8 w-16 animate-pulse rounded-lg bg-muted" />
      <div className="h-8 w-18 animate-pulse rounded-lg bg-muted" />
    </div>
  );
}
