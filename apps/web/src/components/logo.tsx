import Link from "next/link";

import { cn } from "@/lib/utils";

/** A sealed cooking pot whose steam curls like a genie leaving its lamp. */
export function Mark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" fill="none" className={cn("size-8", className)} aria-hidden>
      <path d="M5 17h22c0 6.6-4.4 11-11 11S5 23.600 5 17Z" fill="currentColor" />
      <path d="M3.500 14.500h25" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
      <path
        className="steam"
        d="M16 11.500c-3.600-1.600-3.400-4 -.6-5 2.500-.9 2.300-2.900.4-3.500"
        stroke="var(--saffron)"
        strokeWidth="2.200"
        strokeLinecap="round"
      />
    </svg>
  );
}

export function Logo() {
  return (
    <Link
      href="/"
      className="inline-flex items-center gap-2 rounded-md text-lg font-bold tracking-tight outline-none focus-visible:ring-3 focus-visible:ring-ring/50"
    >
      <Mark />
      Twiggy Genie
    </Link>
  );
}
