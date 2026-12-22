"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { FormProvider, useForm } from "react-hook-form";

import { Button } from "@/components/ui/button";
import { Field, PasswordField } from "@/components/ui/field";
import { api, ApiError, messageOf } from "@/lib/api";
import {
  loginSchema,
  signupSchema,
  tasteDefaults,
  toProfile,
  type LoginValues,
  type SignupValues,
} from "@/lib/validations";

import { useSession } from "./session";
import { TasteFields } from "./taste-fields";

/** Only paths on this site, so a crafted link cannot send people elsewhere after login. */
export function safeNext(next: string | null) {
  if (!next?.startsWith("/")) return "/genie";
  const url = new URL(next, "https://twiggy.invalid");
  return url.origin === "https://twiggy.invalid" ? url.pathname + url.search : "/genie";
}

const explain = (error: unknown) => {
  if (error instanceof ApiError && error.details.fields?.length) {
    return error.details.fields.map(({ field, problem }) => `${field}: ${problem}`).join(". ");
  }
  return messageOf(error);
};

/** Signs in with whatever the request returns, then leaves the page. */
function useAuth() {
  const { token, signIn } = useSession();
  const router = useRouter();
  const [problem, setProblem] = useState<string | null>(null);
  useEffect(() => {
    if (token) router.replace(safeNext(new URLSearchParams(location.search).get("next")));
  }, [token, router]);
  const enter = async (request: Promise<{ token: string }>) => {
    setProblem(null);
    try {
      signIn((await request).token);
    } catch (error) {
      setProblem(explain(error));
    }
  };
  return { problem, enter };
}

function Submit({ busy, problem, children }: { busy: boolean; problem: string | null; children: ReactNode }) {
  return (
    <>
      {problem && (
        <p
          role="alert"
          className="animate-in rounded-lg border border-destructive/40 bg-destructive/10 p-3 duration-200 fade-in-0"
        >
          {problem}
        </p>
      )}
      <Button type="submit" size="lg" className="w-full" disabled={busy}>
        {children}
      </Button>
    </>
  );
}

const linkStyle =
  "rounded-sm text-foreground underline underline-offset-4 outline-none focus-visible:ring-3 focus-visible:ring-ring/50";

export function LoginForm() {
  const { problem, enter } = useAuth();
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginValues>({ resolver: zodResolver(loginSchema), defaultValues: { email: "", password: "" } });
  return (
    <form noValidate onSubmit={handleSubmit((values) => enter(api.logIn(values)))} className="space-y-5">
      <Field label="Email" type="email" autoComplete="email" error={errors.email?.message} {...register("email")} />
      <PasswordField
        label="Password"
        autoComplete="current-password"
        error={errors.password?.message}
        {...register("password")}
      />
      <Submit busy={isSubmitting} problem={problem}>
        {isSubmitting ? "Logging in" : "Log in"}
      </Submit>
      <p className="text-center text-muted-foreground">
        New here?{" "}
        <Link href="/signup" className={linkStyle}>
          Create an account
        </Link>
      </p>
    </form>
  );
}

export function SignupForm() {
  const { problem, enter } = useAuth();
  const form = useForm<SignupValues>({
    resolver: zodResolver(signupSchema),
    defaultValues: { email: "", password: "", ...tasteDefaults() },
  });
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = form;
  const submit = ({ email, password, ...taste }: SignupValues) =>
    enter(api.signUp({ email, password, ...toProfile(taste) }));
  return (
    <FormProvider {...form}>
      <form noValidate onSubmit={handleSubmit(submit)} className="space-y-6">
        <Field label="Email" type="email" autoComplete="email" error={errors.email?.message} {...register("email")} />
        <PasswordField
          label="Password"
          autoComplete="new-password"
          hint="At least 8 characters"
          error={errors.password?.message}
          {...register("password")}
        />
        <TasteFields />
        <Submit busy={isSubmitting} problem={problem}>
          {isSubmitting ? "Creating your account" : "Create account"}
        </Submit>
        <p className="text-center text-muted-foreground">
          Already have an account?{" "}
          <Link href="/login" className={linkStyle}>
            Log in
          </Link>
        </p>
      </form>
    </FormProvider>
  );
}
