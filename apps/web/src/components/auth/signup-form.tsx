"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useActionState, useRef } from "react";

import { AuthCheckbox } from "@/components/auth/auth-checkbox";
import { AuthField } from "@/components/auth/auth-field";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { ApiError, browserApi, unwrap } from "@/lib/api";
import { validateSignup } from "@/lib/auth/validation";
import {
  submitError,
  useFocusFirstInvalid,
  type FieldErrors,
} from "@/lib/forms";

type State = {
  values: { email: string; display_name: string; terms: boolean };
  errors: FieldErrors;
  formError?: string;
  emailTaken?: boolean;
  /** Bumped on each failed submit so focus moves even when the errors look the same. */
  attempt: number;
};

const initialState: State = {
  values: { email: "", display_name: "", terms: false },
  errors: {},
  attempt: 0,
};

export function SignupForm() {
  const router = useRouter();
  const formRef = useRef<HTMLFormElement>(null);

  const [state, action, pending] = useActionState(
    async (prev: State, formData: FormData): Promise<State> => {
      const {
        values: submitted,
        termsAccepted,
        errors,
      } = validateSignup(formData);
      // Never keep the password in state: it would be written back into the DOM.
      const values = {
        email: submitted.email,
        display_name: submitted.display_name,
        terms: termsAccepted,
      };
      const attempt = prev.attempt + 1;
      if (Object.keys(errors).length > 0) return { values, errors, attempt };

      try {
        await unwrap(browserApi.POST("/auth/signup", { body: submitted }));
      } catch (err) {
        if (err instanceof ApiError && err.status === 409)
          return {
            values,
            errors: { email: err.detail },
            emailTaken: true,
            attempt,
          };
        return { values, ...submitError(err), attempt };
      }
      router.push("/");
      router.refresh();
      return { values, errors: {}, attempt };
    },
    initialState,
  );

  useFocusFirstInvalid(formRef, state);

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
            name="display_name"
            label="Full name"
            placeholder="Sita Sharma"
            autoComplete="name"
            defaultValue={state.values.display_name}
            error={state.errors.display_name}
          />
          <AuthField
            name="email"
            label="Email"
            type="email"
            placeholder="you@example.com"
            autoComplete="email"
            defaultValue={state.values.email}
            error={state.errors.email}
          >
            {state.emailTaken && state.errors.email ? (
              <Link
                href="/login"
                className="text-sm font-medium text-brand underline underline-offset-4"
              >
                Sign in instead
              </Link>
            ) : null}
          </AuthField>
          <AuthField
            name="password"
            label="Password"
            type="password"
            autoComplete="new-password"
            placeholder="At least 8 characters"
            error={state.errors.password}
          />
        </div>
        <AuthCheckbox
          name="terms"
          defaultChecked={state.values.terms}
          error={state.errors.terms}
        >
          I agree to the Terms and Privacy Policy
        </AuthCheckbox>
        <Button type="submit" size="lg" className="w-full" disabled={pending}>
          Create account
        </Button>
      </div>
    </form>
  );
}
