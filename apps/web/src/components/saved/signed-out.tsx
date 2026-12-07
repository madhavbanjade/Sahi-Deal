"use client";

import { useSaved } from "@/components/saved/saved-provider";

/** The Saved screen for a visitor who isn't signed in. */
export function SignedOut() {
  const { askSignIn } = useSaved();
  return (
    <div className="mx-auto max-w-content px-4 pt-9 pb-[88px] sm:px-8">
      <h1 className="m-0 font-display text-[clamp(40px,4.6vw,56px)]/[1.05] font-medium tracking-[-0.02em]">
        Saved offers
      </h1>
      <div className="mt-8 rounded-[18px] border-[1.5px] border-dashed border-empty-line px-6 py-12 text-center">
        <h2 className="m-0 font-display text-2xl font-medium">
          Sign in to see your saved offers
        </h2>
        <p className="mx-auto mt-2 mb-0 max-w-[40ch] leading-[1.55] text-muted">
          Save offers with the heart, and we&apos;ll show you here when their
          price changes or they&apos;re about to end.
        </p>
        <button
          type="button"
          onClick={() =>
            askSignIn("Sign in to see your saved offers", "/saved")
          }
          className="btn gobtn mt-[18px] inline-flex min-h-12 items-center rounded-xl border-0 bg-green px-[22px] font-display text-base font-semibold text-white"
        >
          Sign in with Google
        </button>
      </div>
    </div>
  );
}
