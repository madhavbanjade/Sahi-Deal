"use client";

import Link from "next/link";
import { createContext, use, useCallback, useEffect, useState } from "react";

import { SignInDialog } from "@/components/saved/sign-in-dialog";
import { browserApi } from "@/lib/api";

type Deal = { id: number; name: string };
type Toast =
  { kind: "saved" } | { kind: "removed"; deal: Deal } | { kind: "error" };

type Saved = {
  /** null until the first load finishes. */
  ids: Set<number> | null;
  signedIn: boolean | null;
  toggle: (deal: Deal) => void;
  /** Open the sign-in pop-up; after Google the user lands on `next` (default: this page). */
  askSignIn: (title?: string, next?: string) => void;
};

const SavedContext = createContext<Saved | null>(null);

export function useSaved(): Saved {
  const ctx = use(SavedContext);
  if (!ctx) throw new Error("useSaved needs <SavedProvider>");
  return ctx;
}

function here(params: Record<string, string> = {}): string {
  const url = new URL(window.location.href);
  for (const key of ["signin", "save"]) url.searchParams.delete(key);
  for (const [k, v] of Object.entries(params)) url.searchParams.set(k, v);
  return url.pathname + url.search + url.hash;
}

/**
 * Which offers the visitor saved (one `GET /me/saved` in the browser, so cached pages stay
 * cached), the save/remove toast, and the sign-in pop-up. A save tried while signed out comes
 * back as `?save=<id>` after Google and finishes then.
 */
export function SavedProvider({ children }: { children: React.ReactNode }) {
  const [ids, setIds] = useState<Set<number> | null>(null);
  const [signedIn, setSignedIn] = useState<boolean | null>(null);
  const [toast, setToast] = useState<Toast | null>(null);
  const [dialog, setDialog] = useState<{
    title: string;
    next: string;
    failed: boolean;
  } | null>(null);

  const setSaved = useCallback((id: number, on: boolean) => {
    setIds((prev) => {
      const next = new Set(prev);
      if (on) next.add(id);
      else next.delete(id);
      return next;
    });
  }, []);

  const save = useCallback(
    async (deal: Deal, quiet = false) => {
      setSaved(deal.id, true);
      const { response } = await browserApi.PUT("/me/saved/{deal_id}", {
        params: { path: { deal_id: deal.id } },
      });
      if (response.status === 401) {
        // Clicked before the first load told us they're signed out.
        setSaved(deal.id, false);
        setSignedIn(false);
        setDialog({
          title: "Sign in to save this offer",
          next: here({ save: String(deal.id) }),
          failed: false,
        });
      } else if (!response.ok) {
        setSaved(deal.id, false);
        setToast({ kind: "error" });
      } else if (!quiet) setToast({ kind: "saved" });
    },
    [setSaved],
  );

  useEffect(() => {
    let live = true;
    void (async () => {
      const { data, response } = await browserApi.GET("/me/saved");
      if (!live) return;
      const params = new URL(window.location.href).searchParams;
      const ok = response.ok && data !== undefined;
      setSignedIn(ok);
      setIds(new Set(ok ? data.map((s) => s.offer.id) : []));
      if (params.get("signin") === "failed") {
        setDialog({
          title: "Sign in to save this offer",
          next: here(),
          failed: true,
        });
      }
      const pending = Number(params.get("save"));
      if (ok && pending > 0) void save({ id: pending, name: "" });
      if (params.has("signin") || params.has("save")) {
        window.history.replaceState(null, "", here());
      }
    })().catch(() => {
      if (live) {
        setSignedIn(false);
        setIds(new Set());
      }
    });
    return () => {
      live = false;
    };
  }, [save]);

  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(null), 6000);
    return () => clearTimeout(t);
  }, [toast]);

  const askSignIn = useCallback((title?: string, next?: string) => {
    setDialog({
      title: title ?? "Sign in to save this offer",
      next: next ?? here(),
      failed: false,
    });
  }, []);

  const toggle = useCallback(
    (deal: Deal) => {
      // null: still loading; save() asks for sign-in if the API says 401.
      if (signedIn === false) {
        askSignIn(undefined, here({ save: String(deal.id) }));
        return;
      }
      if (!ids?.has(deal.id)) {
        void save(deal);
        return;
      }
      setSaved(deal.id, false);
      void browserApi
        .DELETE("/me/saved/{deal_id}", {
          params: { path: { deal_id: deal.id } },
        })
        .then(({ response }) => {
          if (response.ok) setToast({ kind: "removed", deal });
          else {
            setSaved(deal.id, true);
            setToast({ kind: "error" });
          }
        });
    },
    [signedIn, ids, save, setSaved, askSignIn],
  );

  return (
    <SavedContext value={{ ids, signedIn, toggle, askSignIn }}>
      {children}
      {toast ? (
        <div
          role="status"
          className="rise fixed bottom-4 left-1/2 z-40 flex w-[min(440px,calc(100%-32px))] -translate-x-1/2 items-center gap-3 rounded-xl bg-ink py-3 pr-3.5 pl-4 text-[15px] text-white shadow-[0_12px_32px_rgba(0,0,0,0.25)]"
        >
          {toast.kind === "saved" ? (
            <>
              <span className="flex-1">
                Saved. We&apos;ll tell you if the price drops.
              </span>
              <Link href="/saved" className="font-semibold text-mustard">
                View saved
              </Link>
            </>
          ) : toast.kind === "removed" ? (
            <>
              <span className="flex-1">Removed from saved offers.</span>
              <button
                type="button"
                onClick={() =>
                  void save(toast.deal, true).then(() => setToast(null))
                }
                className="min-h-8 rounded-lg border-0 bg-mustard px-2.5 font-display text-sm font-semibold text-mustard-ink"
              >
                Undo
              </button>
            </>
          ) : (
            <span className="flex-1">
              That didn&apos;t go through. Check your connection and try again.
            </span>
          )}
        </div>
      ) : null}
      <SignInDialog
        open={dialog !== null}
        title={dialog?.title ?? ""}
        next={dialog?.next ?? "/"}
        failed={dialog?.failed ?? false}
        onClose={() => setDialog(null)}
      />
    </SavedContext>
  );
}
