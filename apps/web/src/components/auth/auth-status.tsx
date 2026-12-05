import Link from "next/link";

import { LogoutButton } from "@/components/auth/logout-button";
import { buttonVariants } from "@/components/ui/button";
import { getCurrentUser } from "@/lib/auth/current-user";

/** Header slot: the signed-in user with a sign-out button, or sign-in and sign-up links. Reads cookies, so render it inside `<Suspense>`. */
export async function AuthStatus() {
  const user = await getCurrentUser();

  if (user) {
    return (
      <>
        <span
          title={user.display_name}
          className="max-w-32 truncate text-sm font-medium sm:max-w-56"
        >
          {user.display_name}
        </span>
        <LogoutButton />
      </>
    );
  }

  return (
    <>
      <Link href="/login" className={buttonVariants({ variant: "outline" })}>
        Sign in
      </Link>
      <Link href="/signup" className={buttonVariants()}>
        Sign up
      </Link>
    </>
  );
}
