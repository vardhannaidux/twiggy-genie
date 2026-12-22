import type { Metadata } from "next";

import { AuthForm } from "@/components/account/auth-form";

export const metadata: Metadata = { title: "Sign up" };

export default function SignupPage() {
  return (
    <>
      <h1 className="display text-4xl">Tell Genie how you eat</h1>
      <p className="mt-3 mb-8 text-muted-foreground">
        It checks every dish against these answers. You can change them later.
      </p>
      <AuthForm mode="signup" />
    </>
  );
}
