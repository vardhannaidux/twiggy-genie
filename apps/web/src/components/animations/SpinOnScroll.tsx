"use client";

import { useGSAP } from "@gsap/react";
import { useRef, type ReactNode } from "react";

import { gsap, whenMotionIsOk } from "./motion";

/** Turns and lifts a round thing as the page passes it. */
export function SpinOnScroll({ children, className }: { children: ReactNode; className?: string }) {
  const root = useRef<HTMLDivElement>(null);
  useGSAP(() =>
    whenMotionIsOk(() => {
      gsap.fromTo(
        root.current,
        { rotation: -50, yPercent: 14 },
        {
          rotation: 24,
          yPercent: 0,
          ease: "none",
          scrollTrigger: {
            trigger: root.current!.parentElement,
            start: "top bottom",
            end: "bottom bottom",
            scrub: 0.5,
          },
        },
      );
    }),
  );
  return (
    <div ref={root} className={className}>
      {children}
    </div>
  );
}
