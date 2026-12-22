"use client";

import { useGSAP } from "@gsap/react";
import { useRef, type ReactNode } from "react";

import { cn } from "@/lib/utils";

import { gsap, whenMotionIsOk } from "./motion";

/** A frame that opens as it arrives, while the picture inside drifts slower than the page. */
export function ParallaxSection({ children, className }: { children: ReactNode; className?: string }) {
  const frame = useRef<HTMLDivElement>(null);
  useGSAP(
    () =>
      whenMotionIsOk(() => {
        gsap.from(frame.current, {
          clipPath: "inset(16% 12% 16% 12% round 1.5rem)",
          ease: "none",
          scrollTrigger: { trigger: frame.current, start: "top 95%", end: "top 35%", scrub: 0.4 },
        });
        gsap.fromTo(
          "[data-drift]",
          { yPercent: -7, scale: 1.16 },
          {
            yPercent: 7,
            scale: 1.16,
            ease: "none",
            scrollTrigger: { trigger: frame.current, start: "top bottom", end: "bottom top", scrub: true },
          },
        );
      }),
    { scope: frame },
  );
  return (
    <div
      ref={frame}
      className={cn("relative overflow-hidden", className)}
      style={{ clipPath: "inset(0% 0% 0% 0% round 1rem)" }}
    >
      <div data-drift className="absolute inset-0">
        {children}
      </div>
    </div>
  );
}
