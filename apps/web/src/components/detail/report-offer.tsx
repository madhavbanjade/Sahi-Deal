"use client";

import { useActionState, useRef, useState } from "react";

import { browserApi, unwrap } from "@/lib/api";
import { submitError, useFocusFirstInvalid } from "@/lib/forms";

type State = { attempt: number; done: boolean; error?: string };

/** "Report a wrong offer": opens a short note form that posts to the API. */
export function ReportOffer({ dealId }: { dealId: number }) {
  const [open, setOpen] = useState(false);
  const formRef = useRef<HTMLFormElement>(null);
  const [state, action, pending] = useActionState(
    async (s: State, form: FormData): Promise<State> => {
      try {
        const note = String(form.get("note") ?? "").trim();
        await unwrap(
          browserApi.POST("/deals/{deal_id}/reports", {
            params: { path: { deal_id: dealId } },
            body: { note: note || null },
          }),
        );
        return { attempt: s.attempt, done: true };
      } catch (err) {
        const { errors, formError } = submitError(err);
        return {
          attempt: s.attempt + 1,
          done: false,
          error: errors.note ?? formError,
        };
      }
    },
    { attempt: 0, done: false },
  );
  useFocusFirstInvalid(formRef, state);

  if (state.done) {
    return (
      <p
        role="status"
        className="mt-3.5 mb-0 text-sm font-semibold text-green-hi"
      >
        Thanks. We&apos;ll check this offer on the shop&apos;s page.
      </p>
    );
  }
  if (!open) {
    return (
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="mt-3.5 inline-block border-0 bg-transparent p-0 text-sm font-semibold text-ink underline decoration-orange decoration-2 underline-offset-[5px]"
      >
        Report a wrong offer
      </button>
    );
  }
  return (
    <form
      ref={formRef}
      action={action}
      noValidate
      className="mt-3.5 flex flex-col gap-2"
    >
      <label htmlFor="report-note" className="text-sm font-semibold">
        What looks wrong?
      </label>
      <textarea
        id="report-note"
        name="note"
        rows={3}
        maxLength={500}
        autoFocus
        aria-invalid={state.error ? true : undefined}
        aria-describedby={state.error ? "report-error" : undefined}
        placeholder="For example: the price on the shop's page is Rs 2,100."
        className="w-full rounded-[10px] border border-line bg-surface p-3 text-[15px] text-ink"
      />
      {state.error ? (
        <p id="report-error" role="alert" className="m-0 text-sm text-red-ink">
          {state.error}
        </p>
      ) : null}
      <div className="flex gap-2">
        <button
          type="submit"
          disabled={pending}
          className="btn min-h-11 rounded-[10px] border-0 bg-ink px-4 font-display text-sm font-semibold text-surface"
        >
          {pending ? "Sending…" : "Send report"}
        </button>
        <button
          type="button"
          onClick={() => setOpen(false)}
          className="chipx min-h-11 rounded-[10px] border-0 bg-transparent px-3 text-sm font-medium text-muted"
        >
          Cancel
        </button>
      </div>
    </form>
  );
}
