import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

import { Bowl } from "./bowl";

// Drawn for this site as silver inlay lines, with one saffron accent each.
const accent = { stroke: "var(--saffron)" };
const BOWL = <path d="M7 24h34c0 9.5-6.5 15-17 15S7 33.5 7 24Z" />;
const PLATE = <ellipse cx="24" cy="31" rx="18" ry="6.5" />;

const ART: Record<string, ReactNode> = {
  rice: (
    <>
      {BOWL}
      <path d="M11 24c2.5-8 7-12 13-12s10.5 4 13 12" />
      <path d="m18 19 3-1.5M25 16l3 1.200M22 21.5l3.200-.8M30 20.5l2.5 1.200" style={accent} />
    </>
  ),
  noodles: (
    <>
      {BOWL}
      <path d="M13 24c0-7 6-7 6 0M19 24c0-9 7-9 7 0M26 24c0-7 7-7 7 0" />
      <path d="M27 14 41 6M29 17 42 11" style={accent} />
    </>
  ),
  curry: (
    <>
      <path d="M9 21h30v5c0 8-6 13-15 13S9 34 9 26Z" />
      <path d="M9 24H5M39 24h4M13 21c0-3 5-5 11-5s11 2 11 5" />
      <path d="M20 11c-2-2 2-3 0-5M27 11c-2-2 2-3 0-5" style={accent} />
    </>
  ),
  dosa: (
    <>
      {PLATE}
      <path d="M8 27 36 12c4-1.5 6 3.5 3 6L16 31c-5 1.5-9-1-8-4Z" />
      <path d="M15 27.5 34 17" style={accent} />
    </>
  ),
  idli: (
    <>
      {PLATE}
      <path d="M10 28c0-5 3-8 8-8s8 3 8 8M23 23c1-3 4-5 7-5 5 0 8 3 8 8" />
      <path d="M16 24.5h4M29 22.5h4" style={accent} />
    </>
  ),
  thali: (
    <>
      <circle cx="24" cy="24" r="18" />
      <circle cx="24" cy="12.5" r="3.5" />
      <circle cx="14.5" cy="17.5" r="3.5" />
      <circle cx="33.5" cy="17.5" r="3.5" />
      <circle cx="12.5" cy="27.5" r="3.5" />
      <path d="M19 33c0-7 4-10.5 8.5-10.5S36 26 36 33Z" style={accent} />
    </>
  ),
  seafood: (
    <>
      <path d="M6 24c6-9 18-11 27-1l8-6v14l-8-6c-9 10-21 8-27-1Z" />
      <path d="M20 19c2 3 2 7 0 10" />
      <circle cx="13.5" cy="22.5" r="1.200" style={accent} />
    </>
  ),
  bread: (
    <>
      {PLATE}
      <path d="M11 28c-1-8 6-14 13-14s14 6 13 14" />
      <path d="M19 21.5h.01M25 19h.01M30 23.5h.01M23.5 25h.01" strokeWidth="3" style={accent} />
    </>
  ),
  bun: (
    <>
      <path d="M9 22c0-7 7-11 15-11s15 4 15 11ZM9 31h30c0 5-3 7-7 7H16c-4 0-7-2-7-7Z" />
      <path d="M8 26.5c4-3 6 2.5 10 0s6 2.5 10 0 7 2.5 12 0" style={accent} />
    </>
  ),
  chaat: (
    <>
      {PLATE}
      <circle cx="15" cy="24" r="5.5" />
      <circle cx="32" cy="24" r="5.5" />
      <circle cx="23.5" cy="17.5" r="5.5" />
      <path d="M21.5 14.5c1-1 3-1 4 0" style={accent} />
    </>
  ),
  salad: (
    <>
      {BOWL}
      <path d="M14 24c-3-7 2-11 6-10 1 4 0 7-3 10M24 24c-2-9 3-14 8-14 2 6 0 11-4 14" />
      <path d="m31 12-5 11M18 17l-2 6" style={accent} />
    </>
  ),
  sweet: (
    <>
      {BOWL}
      <circle cx="18" cy="19" r="5" />
      <circle cx="29" cy="19" r="5" />
      <path d="M16.5 16.5c1-.8 2-.8 3 0M27.5 16.5c1-.8 2-.8 3 0" style={accent} />
    </>
  ),
};

// The first match wins, so particular words come before general ones.
const RULES: [RegExp, keyof typeof ART][] = [
  [/noodle/i, "noodles"],
  [/thali/i, "thali"],
  [/dosa/i, "dosa"],
  [/idli|vada$|vada \(|medu/i, "idli"],
  [/vada pav|pav bhaji|dabeli/i, "bun"],
  [/salad|sprouts/i, "salad"],
  [/fish|prawn|crab/i, "seafood"],
  [/chaat|puri\b/i, "chaat"],
  [/bhature|paratha|roll/i, "bread"],
  [/jamun|rasmalai|custard|brownie|chikki/i, "sweet"],
  [/biryani|rice|khichdi|upma|bowl/i, "rice"],
];

/**
 * A small picture of the kind of dish. The biryani illustration appears only on the dish it
 * was made for. Neither claims to show the restaurant's own food.
 */
export function DishArt({ name, className }: { name: string; className?: string }) {
  const box = cn("grid size-12 shrink-0 place-items-center rounded-lg bg-background/60 sm:size-14", className);
  if (/hyderabadi chicken biryani/i.test(name)) {
    return (
      <span className={box} aria-hidden>
        <Bowl sizes="56px" className="size-[88%] transition-transform duration-500 group-hover/dish:rotate-12" />
      </span>
    );
  }
  return (
    <span className={box} aria-hidden>
      <svg
        viewBox="0 0 48 48"
        fill="none"
        stroke="var(--silver)"
        strokeWidth="1.6"
        strokeLinecap="round"
        strokeLinejoin="round"
        className="size-[72%] transition-transform duration-300 group-hover/dish:scale-110"
      >
        {ART[RULES.find(([words]) => words.test(name))?.[1] ?? "curry"]}
      </svg>
    </span>
  );
}
