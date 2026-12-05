import type { Metadata } from "next";
import Link from "next/link";

import { AuthCard } from "@/components/auth/auth-card";
import { AuthScreen } from "@/components/auth/auth-screen";
import { LoginForm } from "@/components/auth/login-form";

export const metadata: Metadata = { title: "Sign in" };

export default function LoginPage() {
  return (
    <AuthScreen
      desktopTitle={
        <>
          Your best price is <i>waiting</i> for you.
        </>
      }
      mobileTitle={
        <>
          Your best price, <i>waiting</i>
        </>
      }
    >
      <AuthCard
        title="Welcome back"
        description="Sign in to see your personal best prices."
        current="login"
        footer={
          <>
            <span>New to sahi deal?</span>
            <Link href="/signup" className="font-medium text-brand">
              Create an account
            </Link>
          </>
        }
      >
        <LoginForm />
      </AuthCard>
    </AuthScreen>
  );
}
