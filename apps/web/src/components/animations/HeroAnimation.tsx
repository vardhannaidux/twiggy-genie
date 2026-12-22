"use client";

import { useGSAP } from "@gsap/react";
import { useRef, type ReactNode } from "react";

import { gsap } from "./motion";

/**
 * The hero's entrance and its answer to the mouse. The entrance is CSS (see globals.css), so the
 * picture and heading are painted before any script loads. Scrolling is FoodImageSequence's job.
 */
export function HeroAnimation({ children }: { children: ReactNode }) {
  const root = useRef<HTMLDivElement>(null);
  useGSAP(
    () => {
      const media = gsap.matchMedia();
      media.add("(prefers-reduced-motion: no-preference) and (pointer: fine) and (min-width: 64rem)", () => {
        const scene = root.current!.querySelector("[data-pointer]");
        if (!scene) return;
        gsap.set(scene, { scale: 1.03 });
        const x = gsap.quickTo(scene, "x", { duration: 1.1, ease: "power3.out" });
        const y = gsap.quickTo(scene, "y", { duration: 1.1, ease: "power3.out" });
        const follow = (event: PointerEvent) => {
          x((event.clientX / innerWidth - 0.5) * -26);
          y((event.clientY / innerHeight - 0.5) * -16);
        };
        const box = root.current!;
        box.addEventListener("pointermove", follow, { passive: true });
        return () => box.removeEventListener("pointermove", follow);
      });
      return () => media.revert();
    },
    { scope: root },
  );
  return <div ref={root}>{children}</div>;
}
