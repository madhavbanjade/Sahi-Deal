"use client";

import { useSyncExternalStore } from "react";

function subscribe(onChange: () => void) {
  window.addEventListener("online", onChange);
  window.addEventListener("offline", onChange);
  return () => {
    window.removeEventListener("online", onChange);
    window.removeEventListener("offline", onChange);
  };
}

/** A bar at the bottom of the screen while the browser is offline. */
export function OfflineBar() {
  const online = useSyncExternalStore(
    subscribe,
    () => navigator.onLine,
    () => true,
  );
  if (online) return null;
  return (
    <div
      role="status"
      className="fixed inset-x-4 bottom-4 z-50 mx-auto flex max-w-[560px] items-center gap-3 rounded-xl bg-ink px-4 py-3.5 text-surface"
    >
      <svg
        width="22"
        height="22"
        viewBox="0 0 24 24"
        aria-hidden="true"
        className="flex-none text-mustard"
      >
        <path
          d="M2 8.5a15 15 0 0 1 20 0 M5 12a10 10 0 0 1 14 0 M8.5 15.5a5 5 0 0 1 7 0 M12 19h.01 M3 3l18 18"
          fill="none"
          stroke="currentColor"
          strokeWidth={2}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
      <span className="flex-1 text-[15px]">
        You&apos;re offline. Prices on this page may be out of date.
      </span>
      <button
        type="button"
        onClick={() => window.location.reload()}
        className="min-h-9 rounded-lg border-0 bg-transparent px-3 font-display text-sm font-semibold text-mustard"
      >
        Retry
      </button>
    </div>
  );
}
