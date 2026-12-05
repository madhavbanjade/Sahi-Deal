/** Visually hidden "Coming soon" text that disabled controls point to with aria-describedby. */
export function ComingSoon({ id }: { id: string }) {
  return (
    <span id={id} className="sr-only">
      Coming soon
    </span>
  );
}

/** "Continue with Google" from the design. There is no Google auth API yet, so it is inert. */
export function GoogleButton() {
  return (
    <>
      <button
        type="button"
        disabled
        title="Coming soon"
        aria-describedby="google-hint"
        className="w-full cursor-not-allowed rounded-xl border-[1.5px] border-brand bg-surface px-4 py-2.5 text-[17px] leading-6 font-semibold text-brand"
      >
        Continue with Google
      </button>
      <ComingSoon id="google-hint" />
    </>
  );
}

/** The "or" rule between the Google button and the form. */
export function OrDivider() {
  return (
    <div
      role="separator"
      aria-label="or"
      className="flex items-center gap-3 text-[13px] text-muted-foreground"
    >
      <span aria-hidden="true" className="h-px flex-1 bg-border" />
      <span aria-hidden="true">or</span>
      <span aria-hidden="true" className="h-px flex-1 bg-border" />
    </div>
  );
}
