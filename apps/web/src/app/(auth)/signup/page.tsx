import type { Metadata } from "next";
import Link from "next/link";

import { AuthCard } from "@/components/auth/auth-card";
import { AuthScreen } from "@/components/auth/auth-screen";
import { SignupForm } from "@/components/auth/signup-form";

export const metadata: Metadata = { title: "Create account" };

export default function SignupPage() {
  return (
    <AuthScreen
      desktopTitle={
        <>
          Save your cards once. See your <i>real best price</i>.
        </>
      }
      mobileTitle={
        <>
          Save your cards <i>once</i>
        </>
      }
    >
      <AuthCard
        title="Create your account"
        description="Free. Takes under a minute."
        current="signup"
        footer={
          <>
            <span>Already have an account?</span>
            <Link href="/login" className="font-medium text-brand">
              Sign in
            </Link>
          </>
        }
      >
        <SignupForm />
      </AuthCard>
    </AuthScreen>
  );
}
