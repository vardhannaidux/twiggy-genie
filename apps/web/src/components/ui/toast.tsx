"use client";

import { Check } from "lucide-react";
import { useSyncExternalStore } from "react";

type Note = { id: number; text: string };

const SHOWN_MS = 2600;
let note: Note | null = null;
let timer: ReturnType<typeof setTimeout> | undefined;
const listeners = new Set<() => void>();
const show = (next: Note | null) => {
  note = next;
  listeners.forEach((notify) => notify());
};

/** Says briefly that something worked. Problems are never shown here, because they must not vanish. */
export function toast(text: string) {
  clearTimeout(timer);
  show({ id: (note?.id ?? 0) + 1, text });
  timer = setTimeout(() => show(null), SHOWN_MS);
}

export function Toaster() {
  const current = useSyncExternalStore(
    (notify) => {
      listeners.add(notify);
      return () => listeners.delete(notify);
    },
    () => note,
    () => null,
  );
  return (
    <div
      aria-live="polite"
      className="pointer-events-none fixed inset-x-0 top-16 z-[60] flex justify-center px-4"
      data-testid="toaster"
    >
      {current && (
        <p
          key={current.id}
          className="flex max-w-sm animate-in items-center gap-2.5 rounded-full border bg-secondary py-2 pr-4 pl-2.5 text-[0.95rem] shadow-lg duration-300 fade-in-0 slide-in-from-top-3"
        >
          <span className="grid size-5 shrink-0 place-items-center rounded-full bg-mint text-background">
            <Check className="size-3.5" strokeWidth={3} aria-hidden />
          </span>
          <span className="min-w-0 truncate">{current.text}</span>
        </p>
      )}
    </div>
  );
}
