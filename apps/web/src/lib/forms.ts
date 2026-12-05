import { useEffect, type RefObject } from "react";

import { ApiError, fieldErrors } from "@/lib/api";

export type FieldErrors = Record<string, string>;

/**
 * Maps a failed form submit to inline field errors (a 422 with per-field issues) or a
 * form-level message. Rethrows anything that is neither an API error nor a network failure.
 */
export function submitError(err: unknown): {
  errors: FieldErrors;
  formError?: string;
} {
  if (err instanceof ApiError) {
    if (err.status !== 422) return { errors: {}, formError: err.detail };
    const fields = fieldErrors(err);
    if (Object.keys(fields).length > 0) return { errors: fields };
    return { errors: {}, formError: "Please check the form and try again." };
  }
  if (err instanceof TypeError)
    return { errors: {}, formError: "Can't reach the server. Try again." };
  throw err;
}

/**
 * After each failed submit (`state.attempt` > 0), focus the first invalid field, or the first
 * input when the error is form-level, so keyboard and screen-reader users land on the problem.
 */
export function useFocusFirstInvalid(
  formRef: RefObject<HTMLFormElement | null>,
  state: { attempt: number },
) {
  useEffect(() => {
    if (state.attempt === 0) return;
    const form = formRef.current;
    const invalid = form?.querySelector<HTMLElement>('[aria-invalid="true"]');
    (invalid ?? form?.querySelector<HTMLElement>("input"))?.focus();
  }, [formRef, state]);
}
