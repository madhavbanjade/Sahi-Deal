"use client";

import { useActionState, useRef } from "react";

import { browserApi, unwrap } from "@/lib/api";
import { submitError, useFocusFirstInvalid } from "@/lib/forms";

type State = {
  attempt: number;
  done: boolean;
  errors: { email?: string; price?: string };
  formError?: string;
};

const label = "text-[13px] text-on-forest-soft";
const input =
  "h-[46px] rounded-[10px] border border-forest-line bg-forest-2 px-3.5 text-base font-medium text-surface aria-invalid:border-red-soft";
const msg = "m-0 text-[13px] font-medium text-red-soft";

/** "Wait for a better price?": email and a price; saved now, emailed when the price drops. */
export function PriceAlert({
  productId,
  suggested,
}: {
  productId: number;
  suggested: number;
}) {
  const formRef = useRef<HTMLFormElement>(null);
  const [state, action, pending] = useActionState(
    async (s: State, form: FormData): Promise<State> => {
      const email = String(form.get("email") ?? "").trim();
      const price = String(form.get("price") ?? "").replace(/[,\s]/g, "");
      const errors: State["errors"] = {};
      if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) {
        errors.email = email.includes("@")
          ? "Add the end of your email, like ram@gmail.com"
          : "Enter an email address, like ram@gmail.com";
      }
      if (!/^\d{1,9}$/.test(price) || Number(price) === 0)
        errors.price = "Use numbers only, like 2700";
      if (errors.email || errors.price)
        return { attempt: s.attempt + 1, done: false, errors };
      try {
        await unwrap(
          browserApi.POST("/price-alerts", {
            body: { email, product_id: productId, below_price: price },
          }),
        );
        return { attempt: s.attempt, done: true, errors: {} };
      } catch (err) {
        const { errors: api, formError } = submitError(err);
        return {
          attempt: s.attempt + 1,
          done: false,
          errors: { email: api.email, price: api.below_price },
          formError,
        };
      }
    },
    { attempt: 0, done: false, errors: {} },
  );
  useFocusFirstInvalid(formRef, state);

  return (
    <section
      aria-labelledby="alert-title"
      className="rounded-[18px] bg-forest p-5 text-surface"
    >
      <h2 id="alert-title" className="m-0 font-display text-xl font-medium">
        Wait for a better price?
      </h2>
      {state.done ? (
        <p
          role="status"
          className="mt-1.5 mb-0 text-sm/normal text-on-forest-soft"
        >
          Done. We&apos;ll email you when any shop sells this below your price.
        </p>
      ) : (
        <>
          <p className="mt-1.5 mb-3.5 text-sm/normal text-on-forest-soft">
            We&apos;ll email you when any shop sells this below your price.
          </p>
          <form
            ref={formRef}
            action={action}
            noValidate
            className="flex flex-col gap-2"
          >
            <label htmlFor="aemail" className={label}>
              Email
            </label>
            <input
              id="aemail"
              name="email"
              type="email"
              autoComplete="email"
              aria-invalid={state.errors.email ? true : undefined}
              aria-describedby={state.errors.email ? "aemail-msg" : undefined}
              className={input}
            />
            {state.errors.email ? (
              <p id="aemail-msg" className={msg}>
                {state.errors.email}
              </p>
            ) : null}
            <label htmlFor="aprice" className={label}>
              Alert me below (Rs)
            </label>
            <input
              id="aprice"
              name="price"
              inputMode="numeric"
              defaultValue={suggested.toLocaleString("en-IN")}
              aria-invalid={state.errors.price ? true : undefined}
              aria-describedby={state.errors.price ? "aprice-msg" : undefined}
              className={input}
            />
            {state.errors.price ? (
              <p id="aprice-msg" className={msg}>
                {state.errors.price}
              </p>
            ) : null}
            {state.formError ? (
              <p role="alert" className={msg}>
                {state.formError}
              </p>
            ) : null}
            <button
              type="submit"
              disabled={pending}
              className="btn fbtn min-h-[46px] rounded-[10px] border-0 bg-mustard font-display text-base font-semibold text-mustard-ink"
            >
              {pending ? "Saving…" : "Set price alert"}
            </button>
          </form>
        </>
      )}
    </section>
  );
}
