"use client";

import { useFormContext, useWatch } from "react-hook-form";

import { Field, FieldError } from "@/components/ui/field";
import { Label } from "@/components/ui/label";
import { ALLERGENS, CITIES, DIETS } from "@/lib/format";
import type { Diet, Profile } from "@/lib/types";
import type { TasteValues } from "@/lib/validations";

/** Diet, allergies, city, address and budget. Used at sign-up and in the profile, inside a FormProvider. */
export function TasteFields({ profile }: { profile?: Profile }) {
  const {
    register,
    control,
    formState: { errors },
  } = useFormContext<TasteValues>();
  const other = useWatch({ control, name: "other" });
  const known = profile?.city && !CITIES.includes(profile.city) ? [profile.city, ...CITIES] : CITIES;
  const chip =
    "flex min-h-11 cursor-pointer items-center rounded-lg border border-input px-3.5 transition-[border-color,background-color,scale] select-none hover:border-silver/60 active:scale-[0.98] has-checked:border-primary has-checked:bg-primary/12 has-focus-visible:ring-3 has-focus-visible:ring-ring/50";
  return (
    <>
      <fieldset>
        <legend className="font-semibold">What do you eat?</legend>
        <div className="mt-2 grid gap-2 sm:grid-cols-2">
          {(Object.keys(DIETS) as Diet[]).map((diet) => (
            <label key={diet} className={`${chip} py-2`}>
              <input
                type="radio"
                value={diet}
                className="sr-only"
                aria-describedby={errors.diet ? "diet-error" : undefined}
                {...register("diet")}
              />
              <span>
                <span className="block font-medium">{DIETS[diet].label}</span>
                <span className="block text-sm text-muted-foreground">{DIETS[diet].hint}</span>
              </span>
            </label>
          ))}
        </div>
        <FieldError id="diet-error">{errors.diet?.message}</FieldError>
      </fieldset>
      <fieldset>
        <legend className="font-semibold">Any allergies?</legend>
        <p className="text-sm text-muted-foreground">Dishes that list these are never offered to you.</p>
        <div className="mt-2 flex flex-wrap gap-2">
          {Object.entries(ALLERGENS).map(([value, label]) => (
            <label key={value} className={chip}>
              <input type="checkbox" value={value} className="sr-only" {...register("allergens")} />
              {label}
            </label>
          ))}
        </div>
        <div className="mt-3">
          <Field
            label="Something else"
            placeholder="Sesame, mustard"
            error={errors.other?.message}
            {...register("other")}
          />
        </div>
        {other.trim() && (
          <p className="mt-1.5 text-sm text-saffron">
            Restaurants don&apos;t record every allergen. If ours can&apos;t be checked for this one, we won&apos;t let
            any dish into your cart.
          </p>
        )}
      </fieldset>
      <Field
        label="Delivery address (optional)"
        hint="House, street and area. Without one, orders go to the city centre."
        placeholder="Flat 4, Lake View Road, Madhapur"
        autoComplete="street-address"
        maxLength={160}
        error={errors.address?.message}
        {...register("address")}
      />
      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <Label htmlFor="city" className="mb-1.5">
            City
          </Label>
          <select
            id="city"
            aria-invalid={errors.city ? true : undefined}
            aria-describedby={errors.city ? "city-error" : undefined}
            {...register("city")}
            className="h-11 w-full rounded-lg border border-input bg-card px-3 transition-colors outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 aria-invalid:border-destructive"
          >
            <option value="" disabled>
              Choose your city
            </option>
            {known.map((city) => (
              <option key={city}>{city}</option>
            ))}
          </select>
          <FieldError id="city-error">{errors.city?.message}</FieldError>
        </div>
        <Field
          label="Budget per order in ₹ (optional)"
          inputMode="numeric"
          placeholder="500"
          error={errors.budget?.message}
          {...register("budget")}
        />
      </div>
    </>
  );
}
