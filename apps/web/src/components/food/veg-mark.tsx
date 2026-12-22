import { VEG_TYPES } from "@/lib/format";
import type { VegType } from "@/lib/types";
import { cn } from "@/lib/utils";

/** The marks printed on food packets in India: a green dot, or a red triangle. */
export function VegMark({ type }: { type: VegType }) {
  const color = { veg: "text-[#4fbf7b]", egg: "text-[#e3b341]", nonveg: "text-[#e8705a]" }[type];
  return (
    <svg viewBox="0 0 16 16" className={cn("size-4 shrink-0", color)} role="img" aria-label={VEG_TYPES[type]}>
      <rect x="1" y="1" width="14" height="14" rx="2" fill="none" stroke="currentColor" strokeWidth="1.5" />
      {type === "nonveg" ? (
        <path d="M8 4.2 12 11.4H4z" fill="currentColor" />
      ) : (
        <circle cx="8" cy="8" r="3.4" fill="currentColor" />
      )}
    </svg>
  );
}
