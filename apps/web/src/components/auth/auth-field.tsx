import { Field, FieldError, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";

type AuthFieldProps = {
  name: string;
  label: string;
  type?: string;
  autoComplete: string;
  placeholder?: string;
  defaultValue?: string;
  error?: string;
  /** Extra content shown below the error (e.g. a link); not part of the description. */
  children?: React.ReactNode;
};

/** Labelled input whose error is its accessible description. */
export function AuthField({
  name,
  label,
  type = "text",
  autoComplete,
  placeholder,
  defaultValue,
  error,
  children,
}: AuthFieldProps) {
  const id = `field-${name}`;
  const errorId = `${id}-error`;
  return (
    <Field data-invalid={error ? true : undefined} className="gap-1.5">
      <FieldLabel htmlFor={id} className="text-sm text-foreground">
        {label}
      </FieldLabel>
      <Input
        id={id}
        name={name}
        type={type}
        autoComplete={autoComplete}
        placeholder={placeholder}
        defaultValue={defaultValue}
        aria-invalid={error ? true : undefined}
        aria-describedby={error ? errorId : undefined}
      />
      {error ? <FieldError id={errorId}>{error}</FieldError> : null}
      {children}
    </Field>
  );
}
