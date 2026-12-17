"use client";

import { useActionState, useRef } from "react";

import { browserApi, unwrap } from "@/lib/api";
import { submitError, useFocusFirstInvalid } from "@/lib/forms";

type State = { attempt: number; done: boolean; error?: string };

async function subscribe(state: State, form: FormData): Promise<State> {
  try {
    await unwrap(
      browserApi.POST("/newsletter", {
        body: { email: String(form.get("email") ?? "") },
      }),
    );
    return { attempt: state.attempt, done: true };
  } catch (err) {
    const { errors, formError } = submitError(err);
    return {
      attempt: state.attempt + 1,
      done: false,
      error: errors.email
        ? "Enter an email address like you@example.com."
        : formError,
    };
  }
}

/** The footer's "Send me deals" form. */
export function NewsletterForm() {
  const [state, action, pending] = useActionState(subscribe, {
    attempt: 0,
    done: false,
  });
  const formRef = useRef<HTMLFormElement>(null);
  useFocusFirstInvalid(formRef, state);

  if (state.done) {
    return (
      <p
        role="status"
        className="m-0 max-w-[460px] flex-[1_1_360px] text-lg font-medium"
      >
        You&apos;re on the list. The first email comes on Friday.
      </p>
    );
  }
  return (
    <form
      ref={formRef}
      action={action}
      noValidate
      className="flex max-w-[460px] flex-[1_1_360px] flex-wrap gap-2"
    >
      <label htmlFor="fmail" className="sr-only">
        Email address
      </label>
      <input
        id="fmail"
        name="email"
        type="email"
        required
        autoComplete="email"
        placeholder="you@example.com"
        aria-invalid={state.error ? true : undefined}
        aria-describedby={state.error ? "fmail-error" : undefined}
        className="h-[50px] min-w-0 flex-[1_1_220px] rounded-xl border border-forest-line bg-forest px-4 text-base text-surface"
      />
      <button
        type="submit"
        disabled={pending}
        className="btn fbtn min-h-[50px] rounded-xl border-0 bg-mustard px-[22px] font-display text-base font-semibold text-mustard-ink disabled:opacity-70"
      >
        {pending ? "Sending…" : "Send me deals"}
      </button>
      {state.error ? (
        <p
          id="fmail-error"
          role="alert"
          className="m-0 w-full text-sm text-mustard-hi"
        >
          {state.error}
        </p>
      ) : null}
    </form>
  );
}
