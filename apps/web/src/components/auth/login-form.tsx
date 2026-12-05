"use client";

import { useRouter } from "next/navigation";
import { useActionState, useEffect, useRef } from "react";

import { AuthCheckbox } from "@/components/auth/auth-checkbox";
import { ComingSoon } from "@/components/auth/auth-coming-soon";
import { AuthField } from "@/components/auth/auth-field";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { ApiError, browserApi, fieldErrors, unwrap } from "@/lib/api";
import { validateLogin, type FieldErrors } from "@/lib/auth/validation";

type State = {
  values: { email: string };
  errors: FieldErrors;
  formError?: string;
  /** Bumped on each failed submit so focus moves even when the errors look the same. */
  attempt: number;
};

const initialState: State = {
  values: { email: "" },
  errors: {},
  attempt: 0,
};

export function LoginForm() {
  const router = useRouter();
  const formRef = useRef<HTMLFormElement>(null);

  const [state, action, pending] = useActionState(
    async (prev: State, formData: FormData): Promise<State> => {
      const { values: submitted, errors } = validateLogin(formData);
      // Never keep the password in state: it would be written back into the DOM.
      const values = { email: submitted.email };
      const attempt = prev.attempt + 1;
      if (Object.keys(errors).length > 0) return { values, errors, attempt };

      try {
        await unwrap(browserApi.POST("/auth/login", { body: submitted }));
      } catch (err) {
        if (err instanceof ApiError) {
          if (err.status === 422) {
            const fields = fieldErrors(err);
            if (Object.keys(fields).length > 0)
              return { values, errors: fields, attempt };
          }
          return {
            values,
            errors: {},
            formError:
              err.status === 422
                ? "Please check the form and try again."
                : err.detail,
            attempt,
          };
        }
        if (err instanceof TypeError)
          return {
            values,
            errors: {},
            formError: "Can't reach the server. Try again.",
            attempt,
          };
        throw err;
      }
      router.push("/");
      router.refresh();
      return { values, errors: {}, attempt };
    },
    initialState,
  );

  useEffect(() => {
    if (state.attempt === 0) return;
    const invalid = formRef.current?.querySelector<HTMLElement>(
      '[aria-invalid="true"]',
    );
    // Form-level errors have no invalid field: focus the email input so keyboard users land in the form.
    (invalid ?? formRef.current?.querySelector<HTMLElement>("input"))?.focus();
  }, [state]);

  return (
    <form ref={formRef} action={action} noValidate>
      <div className="flex flex-col gap-5">
        <div className="flex flex-col gap-3.5">
          {state.formError ? (
            <Alert variant="destructive">
              <AlertDescription>{state.formError}</AlertDescription>
            </Alert>
          ) : null}
          <AuthField
            name="email"
            label="Email"
            type="email"
            placeholder="you@example.com"
            autoComplete="email"
            defaultValue={state.values.email}
            error={state.errors.email}
          />
          <AuthField
            name="password"
            label="Password"
            type="password"
            autoComplete="current-password"
            placeholder="Your password"
            error={state.errors.password}
          />
        </div>
        <div className="flex items-center justify-between gap-3">
          <AuthCheckbox name="remember" disabled hintId="remember-hint">
            Keep me signed in
          </AuthCheckbox>
          <ComingSoon id="remember-hint" />
          <button
            type="button"
            disabled
            aria-describedby="forgot-hint"
            className="shrink-0 cursor-not-allowed whitespace-nowrap p-0 text-sm font-medium text-brand"
          >
            Forgot password?
          </button>
          <ComingSoon id="forgot-hint" />
        </div>
        <Button type="submit" size="lg" className="w-full" disabled={pending}>
          Sign in
        </Button>
      </div>
    </form>
  );
}
