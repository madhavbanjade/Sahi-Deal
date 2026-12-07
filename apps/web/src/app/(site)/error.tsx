"use client"; // Error boundaries must be Client Components.

import { useEffect } from "react";

export default function Error({
  error,
  retry,
}: {
  error: Error & { digest?: string };
  retry: () => void;
}) {
  useEffect(() => {
    console.error(error);
  }, [error]);

  return (
    <div className="mx-auto w-full max-w-content px-4 py-20 sm:px-8">
      <div
        role="alert"
        className="max-w-[560px] rounded-[18px] border border-line bg-white p-6"
      >
        <h1 className="m-0 font-display text-[22px] font-medium">
          We couldn&apos;t load the offers.
        </h1>
        <p className="mt-2 mb-0 leading-[1.55] text-muted">
          Something broke on our side. Try again in a moment. If it keeps
          happening, tell us and quote the code below.
        </p>
        <div className="mt-4 flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={() => retry()}
            className="btn gobtn min-h-[42px] rounded-[10px] border border-green bg-green px-4 font-display text-[15px] font-semibold text-white"
          >
            Try again
          </button>
          {error.digest ? (
            <code className="text-[13px] text-muted">
              Error 500, ref {error.digest}
            </code>
          ) : null}
        </div>
      </div>
    </div>
  );
}
