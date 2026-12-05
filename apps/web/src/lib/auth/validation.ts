import type { Schemas } from "@/lib/api";

// Limits mirror the request models in apps/api/src/sahi_deal/api/auth.py.
// The API stays the authority (EmailStr); the email check here is deliberately loose.
const EMAIL_MAX = 254;
const PASSWORD_MAX = 128;
const SIGNUP_PASSWORD_MIN = 8;
const DISPLAY_NAME_MAX = 80;

export type FieldErrors = Record<string, string>;

function text(fd: FormData, name: string): string {
  const value = fd.get(name);
  return typeof value === "string" ? value : "";
}

function checkEmail(email: string, errors: FieldErrors) {
  if (email.length === 0) errors.email = "Enter your email.";
  else if (!email.includes("@")) errors.email = "Enter a valid email address.";
  else if (email.length > EMAIL_MAX)
    errors.email = `Email must be at most ${EMAIL_MAX} characters.`;
}

export const TERMS_ERROR =
  "Please accept the Terms and Privacy Policy to continue.";

export function validateSignup(fd: FormData): {
  values: Schemas["SignupRequest"];
  /** Terms checkbox: client-side only, never sent to the API. */
  termsAccepted: boolean;
  errors: FieldErrors;
} {
  const values: Schemas["SignupRequest"] = {
    email: text(fd, "email").trim(),
    password: text(fd, "password"),
    display_name: text(fd, "display_name").trim(),
  };
  const errors: FieldErrors = {};

  if (values.display_name.length === 0)
    errors.display_name = "Enter your full name.";
  else if (values.display_name.length > DISPLAY_NAME_MAX)
    errors.display_name = `Full name must be at most ${DISPLAY_NAME_MAX} characters.`;

  checkEmail(values.email, errors);

  if (values.password.length < SIGNUP_PASSWORD_MIN)
    errors.password = `Password must be at least ${SIGNUP_PASSWORD_MIN} characters.`;
  else if (values.password.length > PASSWORD_MAX)
    errors.password = `Password must be at most ${PASSWORD_MAX} characters.`;

  const termsAccepted = fd.get("terms") === "on";
  if (!termsAccepted) errors.terms = TERMS_ERROR;

  return { values, termsAccepted, errors };
}

export function validateLogin(fd: FormData): {
  values: Schemas["LoginRequest"];
  errors: FieldErrors;
} {
  const values: Schemas["LoginRequest"] = {
    email: text(fd, "email").trim(),
    password: text(fd, "password"),
  };
  const errors: FieldErrors = {};

  checkEmail(values.email, errors);

  if (values.password.length === 0) errors.password = "Enter your password.";
  else if (values.password.length > PASSWORD_MAX)
    errors.password = `Password must be at most ${PASSWORD_MAX} characters.`;

  return { values, errors };
}
