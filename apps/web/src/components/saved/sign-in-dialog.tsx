"use client";

import { useEffect, useRef, useState } from "react";

import { LogoMark } from "@/components/layout/logo";
import { BROWSER_API_URL } from "@/lib/api/config";

const sketch = {
  fill: "none",
  className: "stroke-ink",
  strokeWidth: 2.6,
  strokeLinecap: "round" as const,
  strokeLinejoin: "round" as const,
  filter: "url(#skauth)",
};

/** The pop-up's drawn shopping bag: ink lines draw in, colors fill, the % tag swings. */
function BagSketch() {
  return (
    <svg viewBox="0 0 220 240" width="150" height="164" aria-hidden="true">
      <defs>
        <filter id="skauth">
          <feTurbulence
            type="fractalNoise"
            baseFrequency="0.035"
            numOctaves={2}
            seed={5}
          />
          <feDisplacementMap in="SourceGraphic" scale="2.6" />
        </filter>
      </defs>
      <g className="fillin">
        <path d="M40 70 H150 L158 220 H32 Z" className="fill-logo-gold" />
        <path
          d="M150 70 L186 54 L194 206 L158 220 Z"
          className="fill-logo-gold-dark"
        />
      </g>
      <g {...sketch}>
        <path
          className="ink"
          d="M40 70 H150 L158 220 H32 Z M150 70 L186 54 L194 206 L158 220 M40 70 L76 54 H186"
        />
        <path className="ink" d="M68 70 C68 26 124 26 124 70" />
      </g>
      <g className="swingtag-auth">
        <g className="fillin">
          <path
            d="M70 120 L84 106 H140 V150 H84 Z"
            className="fill-logo-cream"
          />
        </g>
        <g {...sketch}>
          <path className="ink" d="M70 120 L84 106 H140 V150 H84 Z" />
          <circle className="ink" cx="84" cy="128" r="4" />
          <path className="ink" d="M68 70 C60 92 70 112 84 124" />
        </g>
        <text
          x="112"
          y="136"
          textAnchor="middle"
          className="fill-ink font-display text-[20px] font-semibold"
        >
          %
        </text>
      </g>
    </svg>
  );
}

function GoogleG() {
  return (
    <svg width="20" height="20" viewBox="0 0 48 48" aria-hidden="true">
      <path
        fill="#FFC107"
        d="M43.6 20.5H42V20H24v8h11.3C33.7 32.7 29.2 36 24 36c-6.6 0-12-5.4-12-12s5.4-12 12-12c3.1 0 5.8 1.2 7.9 3.1l5.7-5.7C34 6.1 29.3 4 24 4 12.9 4 4 12.9 4 24s8.9 20 20 20 20-8.9 20-20c0-1.3-.1-2.4-.4-3.5z"
      />
      <path
        fill="#FF3D00"
        d="M6.3 14.7l6.6 4.8C14.7 15.1 19 12 24 12c3.1 0 5.8 1.2 7.9 3.1l5.7-5.7C34 6.1 29.3 4 24 4 16.3 4 9.7 8.3 6.3 14.7z"
      />
      <path
        fill="#4CAF50"
        d="M24 44c5.2 0 9.9-2 13.4-5.2l-6.2-5.2C29.2 35.1 26.7 36 24 36c-5.2 0-9.6-3.3-11.3-8l-6.5 5C9.5 39.6 16.2 44 24 44z"
      />
      <path
        fill="#1976D2"
        d="M43.6 20.5H42V20H24v8h11.3c-.8 2.2-2.2 4.2-4.1 5.6l6.2 5.2C37 39.2 44 34 44 24c0-1.3-.1-2.4-.4-3.5z"
      />
    </svg>
  );
}

export function WarnIcon({ size = 18 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      aria-hidden="true"
      className="mt-px flex-none"
    >
      <path
        d="M12 3l10 18H2z M12 10v5 M12 18h.01"
        fill="none"
        stroke="currentColor"
        strokeWidth={2}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

type Props = {
  open: boolean;
  title: string;
  /** Where Google sends the user back to (a path on this site). */
  next: string;
  failed: boolean;
  onClose: () => void;
};

/** The "Sign in to save this offer" pop-up. Google is the only way in. */
export function SignInDialog({ open, title, next, failed, onClose }: Props) {
  const ref = useRef<HTMLDialogElement>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
  }, [open]);

  function signIn() {
    setBusy(true);
    // The API's own origin, not a Next.js page, so a full navigation.
    // eslint-disable-next-line @next/next/no-location-assign-relative-destination
    window.location.href = `${BROWSER_API_URL}/auth/google/start?next=${encodeURIComponent(next)}`;
  }

  return (
    <dialog
      ref={ref}
      aria-labelledby="auth-title"
      onCancel={(e) => {
        e.preventDefault();
        onClose();
      }}
      className="fixed inset-0 m-0 h-full max-h-none w-full max-w-none bg-transparent p-0 backdrop:bg-transparent"
    >
      {open ? (
        <>
          <div
            className="scrim absolute inset-0 bg-scrim backdrop-blur-[3px]"
            onClick={onClose}
          />
          <div className="pop absolute top-1/2 left-1/2 flex max-h-[calc(100%-32px)] w-[min(880px,calc(100%-32px))] [transform:translate(-50%,-50%)] flex-wrap overflow-auto rounded-[22px] bg-white shadow-[0_30px_80px_rgba(0,0,0,0.35)]">
            <section className="relative flex flex-[1_1_340px] flex-col justify-between gap-6 bg-forest px-8 pt-[30px] pb-[34px] text-white">
              <span role="img" aria-label="Sahi Deal">
                <LogoMark />
              </span>
              <div>
                <div className="stage mb-2.5">
                  <div className="tilt w-[150px] [animation-duration:8s]">
                    <BagSketch />
                  </div>
                </div>
                <p className="m-0 font-display text-[26px]/[1.12] font-medium tracking-[-0.01em]">
                  Keep the deals you mean to buy.
                </p>
                <ul className="mt-4 mb-0 flex list-none flex-col gap-2.5 p-0 text-[15px] text-on-forest-list">
                  {[
                    "Save offers on any device",
                    "Email when a saved price drops",
                    "See which offers end soon",
                  ].map((line, i) => (
                    <li key={line} className="flex items-baseline gap-2.5">
                      <span className="font-bold text-mustard">0{i + 1}</span>
                      {line}
                    </li>
                  ))}
                </ul>
              </div>
            </section>
            <div className="relative flex-[1_1_380px] px-9 pt-11 pb-8">
              <button
                type="button"
                aria-label="Close"
                onClick={onClose}
                className="xclose absolute top-3.5 right-3.5 grid h-10 w-10 place-items-center rounded-[10px] border-0 bg-transparent text-muted"
              >
                <svg
                  width="18"
                  height="18"
                  viewBox="0 0 24 24"
                  aria-hidden="true"
                >
                  <path
                    d="M6 6l12 12M18 6L6 18"
                    stroke="currentColor"
                    strokeWidth={2.2}
                    strokeLinecap="round"
                  />
                </svg>
              </button>
              <h2
                id="auth-title"
                className="m-0 font-display text-[32px]/[1.1] font-medium tracking-[-0.02em]"
              >
                {title}
              </h2>
              <p className="mt-2.5 mb-0 text-base/[1.55] text-muted">
                One tap with your Google account. No new password to remember.
              </p>
              <button
                type="button"
                onClick={signIn}
                disabled={busy}
                aria-busy={busy}
                className="gbtn mt-[26px] flex min-h-[54px] w-full items-center justify-center gap-3 rounded-xl border border-google-line bg-white px-5 text-[17px] font-medium text-google-ink"
              >
                {busy ? (
                  <>
                    <svg
                      className="spin"
                      width="20"
                      height="20"
                      viewBox="0 0 24 24"
                      aria-hidden="true"
                    >
                      <circle
                        cx="12"
                        cy="12"
                        r="9"
                        fill="none"
                        className="stroke-line"
                        strokeWidth={3}
                      />
                      <path
                        d="M12 3a9 9 0 0 1 9 9"
                        fill="none"
                        className="stroke-green"
                        strokeWidth={3}
                        strokeLinecap="round"
                      />
                    </svg>
                    <span>Opening Google…</span>
                  </>
                ) : (
                  <>
                    <GoogleG />
                    <span>Continue with Google</span>
                  </>
                )}
              </button>
              {failed && !busy ? (
                <div
                  role="alert"
                  className="mt-3 flex gap-2.5 rounded-xl bg-red-soft px-3.5 py-3 text-sm/normal text-red-ink"
                >
                  <WarnIcon />
                  <span>
                    Google sign-in was closed before it finished. Try again, it
                    only takes a moment.
                  </span>
                </div>
              ) : null}
              <p className="mt-[18px] mb-0 text-sm/[1.55] text-muted">
                <b className="font-semibold text-ink">
                  We only get your name, email and photo.
                </b>{" "}
                We never see your Google password, read your emails or post
                anything.
              </p>
              <button
                type="button"
                onClick={onClose}
                className="later mt-3.5 min-h-10 border-0 bg-transparent p-0 text-[15px] font-semibold text-muted underline decoration-orange decoration-2 underline-offset-[5px]"
              >
                Not now, keep browsing
              </button>
            </div>
          </div>
        </>
      ) : null}
    </dialog>
  );
}
