"use client";

import { useState, type FormEvent } from "react";

import { useShop } from "@/components/shop/use-shop";
import { Button } from "@/components/ui/button";
import { api, messageOf } from "@/lib/api";

import { useSession } from "./session";
import { readTaste, TasteFields } from "./taste-fields";

export function ProfileForm() {
  const { token, me, setMe, signOut } = useSession();
  const { reloadCart, setReview } = useShop();
  const [state, setState] = useState<"idle" | "saving" | "saved">("idle");
  const [problem, setProblem] = useState<string | null>(null);
  if (!token || !me) return null;

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const taste = readTaste(new FormData(event.currentTarget));
    setState("saving");
    setProblem(null);
    try {
      setMe(await api.updateProfile(token, taste));
      setState("saved");
      // The new rules may affect the cart, and any order waiting for a yes is void.
      setReview(null);
      await reloadCart();
    } catch (error) {
      setProblem(messageOf(error));
      setState("idle");
    }
  };

  return (
    <div className="min-h-0 flex-1 overflow-y-auto">
      <div className="mx-auto w-full max-w-xl px-4 py-6 sm:px-6">
        <h1 className="display text-3xl sm:text-4xl">Your taste</h1>
        <p className="mt-2 text-muted-foreground">{me.email ?? "Evaluation account"}</p>
        <form onSubmit={submit} onChange={() => setState("idle")} className="mt-8 space-y-6">
          <TasteFields profile={me.profile} />
          {problem && (
            <p role="alert" className="text-destructive">
              {problem}
            </p>
          )}
          <div className="flex items-center gap-4">
            <Button type="submit" size="lg" disabled={state === "saving"}>
              {state === "saving" ? "Saving" : "Save changes"}
            </Button>
            <span role="status" className="text-mint">
              {state === "saved" && "Saved"}
            </span>
          </div>
        </form>
        <div className="mt-10 border-t pt-6">
          <Button variant="outline" onClick={signOut}>
            Log out
          </Button>
        </div>
      </div>
    </div>
  );
}
