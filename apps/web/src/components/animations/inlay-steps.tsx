"use client";

import { useGSAP } from "@gsap/react";
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { useRef, type ReactNode } from "react";

/** Draws the silver line beside a list as it is read, lighting each item it reaches. */
export function InlaySteps({ children }: { children: ReactNode }) {
  const root = useRef<HTMLDivElement>(null);
  useGSAP(
    () => {
      gsap.registerPlugin(ScrollTrigger);
      const media = gsap.matchMedia();
      media.add("(prefers-reduced-motion: no-preference)", () => {
        gsap.from("[data-line]", {
          scaleY: 0,
          transformOrigin: "top",
          ease: "none",
          scrollTrigger: { trigger: root.current, start: "top 60%", end: "bottom 60%", scrub: 0.4 },
        });
        gsap.utils.toArray<HTMLElement>("[data-step]").forEach((step) =>
          gsap.from(step, {
            opacity: 0.4,
            ease: "none",
            scrollTrigger: { trigger: step, start: "top 72%", end: "top 52%", scrub: 0.3 },
          }),
        );
      });
      return () => media.revert();
    },
    { scope: root },
  );
  return (
    <div ref={root} className="relative">
      <span data-line className="absolute top-2 bottom-2 left-0 w-px bg-silver" aria-hidden />
      {children}
    </div>
  );
}
