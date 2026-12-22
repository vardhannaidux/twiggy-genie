"use client";

import { useState } from "react";

import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ALLERGENS, CITIES, DIETS } from "@/lib/format";
import type { Diet, Profile, ProfileInput } from "@/lib/types";

/** Diet, allergies, city and budget. Native controls, read with FormData. */
export function TasteFields({ profile }: { profile?: Profile }) {
  const [other, setOther] = useState(profile?.unverified_allergens.join(", ") ?? "");
  const known = profile?.city && !CITIES.includes(profile.city) ? [profile.city, ...CITIES] : CITIES;
  const chip =
    "flex min-h-11 cursor-pointer items-center rounded-lg border border-input px-3.5 transition-colors has-checked:border-primary has-checked:bg-primary/12 has-focus-visible:ring-3 has-focus-visible:ring-ring/50";
  return (
    <>
      <fieldset>
        <legend className="font-semibold">What do you eat?</legend>
        <div className="mt-2 grid gap-2 sm:grid-cols-2">
          {(Object.keys(DIETS) as Diet[]).map((diet) => (
            <label key={diet} className={`${chip} py-2`}>
              <input
                type="radio"
                name="diet"
                value={diet}
                required
                defaultChecked={profile?.diet === diet}
                className="sr-only"
              />
              <span>
                <span className="block font-medium">{DIETS[diet].label}</span>
                <span className="block text-sm text-muted-foreground">{DIETS[diet].hint}</span>
              </span>
            </label>
          ))}
        </div>
      </fieldset>
      <fieldset>
        <legend className="font-semibold">Any allergies?</legend>
        <p className="text-sm text-muted-foreground">Dishes that list these are never offered to you.</p>
        <div className="mt-2 flex flex-wrap gap-2">
          {Object.entries(ALLERGENS).map(([value, label]) => (
            <label key={value} className={chip}>
              <input
                type="checkbox"
                name="allergens"
                value={value}
                defaultChecked={profile?.allergens.some((a) => a === value)}
                className="sr-only"
              />
              {label}
            </label>
          ))}
        </div>
        <Label htmlFor="other" className="mt-3 mb-1.5">
          Something else
        </Label>
        <Input
          id="other"
          name="other"
          maxLength={200}
          value={other}
          onChange={(e) => setOther(e.target.value)}
          placeholder="Sesame, mustard"
        />
        {other.trim() && (
          <p className="mt-1.5 text-sm text-saffron">
            Restaurants don&apos;t record every allergen. If ours can&apos;t be checked for this one, we won&apos;t let
            any dish into your cart.
          </p>
        )}
      </fieldset>
      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <Label htmlFor="city" className="mb-1.5">
            City
          </Label>
          <select
            id="city"
            name="city"
            required
            defaultValue={profile?.city ?? ""}
            className="h-11 w-full rounded-lg border border-input bg-card px-3 outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50"
          >
            <option value="" disabled>
              Choose your city
            </option>
            {known.map((city) => (
              <option key={city}>{city}</option>
            ))}
          </select>
        </div>
        <div>
          <Label htmlFor="budget" className="mb-1.5">
            Budget per order in ₹ (optional)
          </Label>
          <Input
            id="budget"
            name="budget"
            type="number"
            min={1}
            max={1000000}
            step={1}
            inputMode="numeric"
            defaultValue={profile?.budget ?? ""}
            placeholder="500"
          />
        </div>
      </div>
    </>
  );
}

export function readTaste(form: FormData): ProfileInput {
  const other = String(form.get("other") ?? "")
    .split(",")
    .map((name) => name.trim())
    .filter(Boolean);
  return {
    diet: form.get("diet") as Diet,
    allergens: [...form.getAll("allergens").map(String), ...other],
    city: String(form.get("city") || "") || null,
    budget: Number(form.get("budget")) || null,
  };
}
