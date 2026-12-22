"use client";

import { useGSAP } from "@gsap/react";
import { Flip } from "gsap/Flip";
import { useMemo, useRef, useState } from "react";

import { gsap } from "@/components/animations/motion";
import { DishArt } from "@/components/food/dish-art";
import { VegMark } from "@/components/food/veg-mark";
import { ALLERGENS, DIETS, rupees } from "@/lib/format";
import sample from "@/lib/sample-dishes.json";
import type { Allergen, Diet, VegType } from "@/lib/types";
import { cn } from "@/lib/utils";

type SampleDish = Omit<(typeof sample)[number], "veg_type" | "allergens"> & {
  veg_type: VegType;
  allergens: Allergen[];
};
const DISHES = sample as SampleDish[];
const OFFERED = (Object.keys(ALLERGENS) as Allergen[]).filter((a) => DISHES.some((d) => d.allergens.includes(a)));
const EATS: Record<Diet, VegType[]> = {
  veg: ["veg"],
  eggetarian: ["veg", "egg"],
  jain: ["veg"],
  nonveg: ["veg", "egg", "nonveg"],
};

/** A picture of the server's rules, for the home page only. Real orders are checked by the server. */
function whyNot(dish: SampleDish, diet: Diet, avoid: Allergen[]) {
  if (!EATS[diet].includes(dish.veg_type)) return dish.veg_type === "egg" ? "Has egg" : "Not vegetarian";
  if (diet === "jain" && !dish.jain_friendly) return "Not marked Jain-friendly";
  const found = dish.allergens.filter((a) => avoid.includes(a)).map((a) => ALLERGENS[a].toLowerCase());
  return found.length ? `Contains ${found.join(" and ")}` : null;
}

const chip =
  "min-h-11 rounded-full border border-input px-4 text-[0.95rem] font-medium transition-colors outline-none hover:border-silver/60 focus-visible:ring-3 focus-visible:ring-ring/50 aria-pressed:border-primary aria-pressed:bg-primary aria-pressed:text-primary-foreground";

export function TasteDemo() {
  const [diet, setDiet] = useState<Diet>("veg");
  const [avoid, setAvoid] = useState<Allergen[]>([]);
  const grid = useRef<HTMLUListElement>(null);
  const before = useRef<Flip.FlipState | null>(null);

  const judged = useMemo(() => {
    const all = DISHES.map((dish) => ({ dish, reason: whyNot(dish, diet, avoid) }));
    return [...all.filter((d) => !d.reason), ...all.filter((d) => d.reason)];
  }, [diet, avoid]);
  const left = judged.filter((d) => !d.reason).length;

  const change = (update: () => void) => {
    gsap.registerPlugin(Flip);
    before.current = matchMedia("(prefers-reduced-motion: reduce)").matches
      ? null
      : Flip.getState(grid.current!.children);
    update();
  };
  useGSAP(
    () => {
      if (before.current) Flip.from(before.current, { duration: 0.65, ease: "power3.inOut", stagger: 0.015 });
      before.current = null;
    },
    { dependencies: [judged], scope: grid },
  );

  return (
    <div className="grid gap-10 lg:grid-cols-[19rem_1fr] lg:gap-16">
      <div className="space-y-7">
        <div role="group" aria-labelledby="demo-diet">
          <p id="demo-diet" className="font-semibold">
            I eat
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
            {(Object.keys(DIETS) as Diet[]).map((value) => (
              <button
                key={value}
                type="button"
                className={chip}
                aria-pressed={diet === value}
                onClick={() => change(() => setDiet(value))}
              >
                {DIETS[value].label}
              </button>
            ))}
          </div>
        </div>
        <div role="group" aria-labelledby="demo-avoid">
          <p id="demo-avoid" className="font-semibold">
            I avoid
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
            {OFFERED.map((value) => (
              <button
                key={value}
                type="button"
                className={chip}
                aria-pressed={avoid.includes(value)}
                onClick={() =>
                  change(() => setAvoid(avoid.includes(value) ? avoid.filter((a) => a !== value) : [...avoid, value]))
                }
              >
                {ALLERGENS[value]}
              </button>
            ))}
          </div>
        </div>
        <p aria-live="polite" className="text-muted-foreground" data-testid="demo-count">
          <span className="display tabular mr-2 text-5xl text-foreground">{left}</span>
          of {DISHES.length} dishes fit you
        </p>
      </div>
      <ul ref={grid} className="grid grid-cols-2 gap-3 xl:grid-cols-3">
        {judged.map(({ dish, reason }) => (
          <li
            key={dish.id}
            data-fits={!reason}
            className={cn(
              "group/dish flex flex-col rounded-xl border bg-background p-3.5 transition-colors sm:flex-row sm:gap-3.5",
              reason && "border-dashed bg-transparent text-muted-foreground",
            )}
          >
            <DishArt name={dish.name} className={cn("bg-card", reason && "opacity-35 grayscale")} />
            <div className="mt-3 min-w-0 sm:mt-0.5">
              <h3 className={cn("leading-snug font-semibold text-pretty", reason && "line-through decoration-1")}>
                {dish.name}
              </h3>
              {reason ? (
                <p className="mt-1 text-sm text-destructive">{reason}</p>
              ) : (
                <p className="mt-1 flex flex-wrap items-center gap-x-2 text-sm text-muted-foreground">
                  <VegMark type={dish.veg_type} />
                  <span className="tabular">{rupees(dish.price)}</span>
                </p>
              )}
              <p className="mt-1 text-sm text-muted-foreground">
                {dish.restaurant}, {dish.city}
              </p>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
