import { Field, FieldError } from "@/components/ui/field";

type AuthCheckboxProps = {
  name: string;
  defaultChecked?: boolean;
  error?: string;
  /** Not wired to an API yet: shown but inert, described by the element with this id. */
  disabled?: boolean;
  hintId?: string;
  children: React.ReactNode;
};

/** Native checkbox styled to the Figma spec; the error is its accessible description. */
export function AuthCheckbox({
  name,
  defaultChecked,
  error,
  disabled,
  hintId,
  children,
}: AuthCheckboxProps) {
  const id = `field-${name}`;
  const errorId = `${id}-error`;
  return (
    <Field data-invalid={error ? true : undefined} className="gap-1.5">
      <label
        htmlFor={id}
        className={`flex items-center gap-2.5 whitespace-nowrap text-sm text-foreground ${disabled ? "cursor-not-allowed" : ""}`}
      >
        <span className="relative inline-flex size-4.5 shrink-0">
          <input
            id={id}
            name={name}
            type="checkbox"
            defaultChecked={defaultChecked}
            aria-invalid={error ? true : undefined}
            disabled={disabled}
            aria-describedby={
              [error ? errorId : null, hintId].filter(Boolean).join(" ") ||
              undefined
            }
            className="peer size-4.5 cursor-pointer disabled:cursor-not-allowed appearance-none rounded-sm border-[1.5px] border-muted-foreground bg-surface outline-none checked:border-brand checked:bg-brand focus-visible:ring-3 focus-visible:ring-ring/50 aria-invalid:border-destructive"
          />
          <svg
            viewBox="0 0 18 18"
            aria-hidden="true"
            focusable="false"
            className="pointer-events-none absolute inset-0 hidden size-4.5 peer-checked:block"
          >
            <path
              d="M4.5 9.5l3 3 6-7"
              fill="none"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              className="stroke-brand-foreground"
            />
          </svg>
        </span>
        <span>{children}</span>
      </label>
      {error ? <FieldError id={errorId}>{error}</FieldError> : null}
    </Field>
  );
}
