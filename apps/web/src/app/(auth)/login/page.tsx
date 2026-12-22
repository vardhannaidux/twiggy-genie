import type { Metadata } from "next";

import { AuthForm } from "@/components/account/auth-form";

export const metadata: Metadata = { title: "Log in" };

export default function LoginPage() {
  return (
    <>
      <h1 className="display mb-8 text-4xl">Welcome back</h1>
      <AuthForm mode="login" />
    </>
  );
}
