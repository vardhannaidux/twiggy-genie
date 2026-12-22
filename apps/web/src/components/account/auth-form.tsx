"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { api, ApiError, messageOf } from "@/lib/api";

import { useSession } from "./session";
import { readTaste, TasteFields } from "./taste-fields";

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

export function AuthForm({ mode }: { mode: "login" | "signup" }) {
  const { token, signIn } = useSession();
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const signUp = mode === "signup";

  useEffect(() => {
    if (token) router.replace(safeNext(new URLSearchParams(location.search).get("next")));
  }, [token, router]);

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (busy) return;
    const form = new FormData(event.currentTarget);
    const account = { email: String(form.get("email")), password: String(form.get("password")) };
    setBusy(true);
    setProblem(null);
    try {
      const { token: next } = signUp
        ? await api.signUp({ ...account, ...readTaste(form) })
        : await api.logIn(account);
      signIn(next);
    } catch (error) {
      setProblem(explain(error));
      setBusy(false);
    }
  };

  return (
    <form onSubmit={submit} className="space-y-6">
      <div className="space-y-4">
        <div>
          <Label htmlFor="email" className="mb-1.5">
            Email
          </Label>
          <Input id="email" name="email" type="email" autoComplete="email" required />
        </div>
        <div>
          <Label htmlFor="password" className="mb-1.5">
            Password
          </Label>
          <Input
            id="password"
            name="password"
            type="password"
            autoComplete={signUp ? "new-password" : "current-password"}
            minLength={signUp ? 8 : undefined}
            maxLength={128}
            required
            aria-describedby={signUp ? "password-hint" : undefined}
          />
          {signUp && (
            <p id="password-hint" className="mt-1.5 text-sm text-muted-foreground">
              At least 8 characters
            </p>
          )}
        </div>
      </div>
      {signUp && <TasteFields />}
      {problem && (
        <p role="alert" className="text-destructive">
          {problem}
        </p>
      )}
      <Button type="submit" size="lg" className="w-full" disabled={busy}>
        {signUp ? (busy ? "Creating your account" : "Create account") : busy ? "Logging in" : "Log in"}
      </Button>
      <p className="text-center text-muted-foreground">
        {signUp ? "Already have an account? " : "New here? "}
        <Link href={signUp ? "/login" : "/signup"} className="text-foreground underline underline-offset-4">
          {signUp ? "Log in" : "Create an account"}
        </Link>
      </p>
    </form>
  );
}
