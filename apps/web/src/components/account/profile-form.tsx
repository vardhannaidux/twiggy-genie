"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { FormProvider, useForm } from "react-hook-form";

import { useShop } from "@/components/shop/use-shop";
import { Button } from "@/components/ui/button";
import { api, messageOf } from "@/lib/api";
import type { Me } from "@/lib/types";
import { tasteDefaults, tasteSchema, toProfile, type TasteValues } from "@/lib/validations";

import { useSession } from "./session";
import { TasteFields } from "./taste-fields";

export function ProfileForm() {
  const { token, me } = useSession();
  return token && me ? <LoadedForm token={token} me={me} /> : null;
}

function LoadedForm({ token, me }: { token: string; me: Me }) {
  const { setMe, signOut } = useSession();
  const queries = useQueryClient();
  const form = useForm<TasteValues>({ resolver: zodResolver(tasteSchema), defaultValues: tasteDefaults(me.profile) });
  const { reloadCart, setReview } = useShop();
  const [state, setState] = useState<"idle" | "saving" | "saved">("idle");
  const [problem, setProblem] = useState<string | null>(null);

  const submit = async (values: TasteValues) => {
    setState("saving");
    setProblem(null);
    try {
      setMe(await api.updateProfile(token, toProfile(values)));
      setState("saved");
      // The new rules may affect the cart, and any order waiting for a yes is void.
      setReview(null);
      // Searches and menus were judged by the old rules.
      queries.removeQueries();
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
        <FormProvider {...form}>
          <form
            noValidate
            onSubmit={form.handleSubmit(submit)}
            onChange={() => setState("idle")}
            className="mt-8 space-y-6"
          >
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
        </FormProvider>
        <div className="mt-10 border-t pt-6">
          <Button variant="outline" onClick={signOut}>
            Log out
          </Button>
        </div>
      </div>
    </div>
  );
}
