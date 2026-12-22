"use client";

import { useEffect, useState } from "react";

import { API_URL } from "@/lib/api";

const SLOW = 3_000;
const SLEEPS_AFTER = 10 * 60_000;

/** The free server sleeps when idle. This wakes it as soon as someone arrives, and says so if it takes long. */
export function WakeNotice() {
  const [waking, setWaking] = useState(false);
  useEffect(() => {
    let asked = 0;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const stop = new AbortController();
    const knock = async () => {
      if (document.hidden || Date.now() - asked < SLEEPS_AFTER) return;
      asked = Date.now();
      clearTimeout(timer);
      timer = setTimeout(() => setWaking(true), SLOW);
      try {
        await fetch(`${API_URL}/healthz`, { cache: "no-store", signal: stop.signal });
      } catch {
        // Whatever the person does next will explain a failure.
      }
      clearTimeout(timer);
      if (!stop.signal.aborted) setWaking(false);
    };
    void knock();
    document.addEventListener("visibilitychange", knock);
    return () => {
      stop.abort();
      clearTimeout(timer);
      document.removeEventListener("visibilitychange", knock);
    };
  }, []);
  return (
    <div aria-live="polite" className="pointer-events-none fixed inset-x-0 top-20 z-50 flex justify-center px-4">
      {waking && (
        <p className="animate-in rounded-lg border bg-card px-4 py-2.5 text-sm shadow-lg duration-300 fade-in-0 slide-in-from-top-2">
          Waking up the kitchen. After a quiet spell this can take a minute.
        </p>
      )}
    </div>
  );
}
