"use client";

import { useGSAP } from "@gsap/react";
import { useRef, type ReactNode } from "react";

import { gsap, ScrollTrigger, whenMotionIsOk } from "./motion";

/** Brings in each [data-reveal] inside it, a few at a time, as they enter the screen. */
export function ScrollReveal({ children, className }: { children: ReactNode; className?: string }) {
  const root = useRef<HTMLDivElement>(null);
  useGSAP(
    () =>
      whenMotionIsOk(() => {
        const items = gsap.utils.toArray<HTMLElement>("[data-reveal]", root.current);
        // Only opacity: hiding them fully would also hide them from screen readers.
        gsap.set(items, { opacity: 0, y: 36 });
        ScrollTrigger.batch(items, {
          start: "top 90%",
          once: true,
          onEnter: (batch) =>
            gsap.to(batch, {
              opacity: 1,
              y: 0,
              duration: 0.8,
              stagger: 0.08,
              ease: "power3.out",
              clearProps: "transform",
            }),
        });
      }),
    { scope: root },
  );
  return (
    <div ref={root} className={className}>
      {children}
    </div>
  );
}
