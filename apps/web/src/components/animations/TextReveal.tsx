"use client";

import { useGSAP } from "@gsap/react";
import { SplitText } from "gsap/SplitText";
import { useRef, type ReactNode } from "react";

import { gsap, whenMotionIsOk } from "./motion";

type Props = {
  children: ReactNode;
  as?: "h2" | "p";
  /** lines rise from behind an edge once. words light up as the page scrolls past. */
  by?: "lines" | "words";
  className?: string;
};

/** Text that arrives as it is read. Without JavaScript or motion it is ordinary text. */
export function TextReveal({ children, as: Tag = "h2", by = "lines", className }: Props) {
  const text = useRef<HTMLHeadingElement & HTMLParagraphElement>(null);
  useGSAP(() => {
    gsap.registerPlugin(SplitText);
    return whenMotionIsOk(() => {
      const element = text.current!;
      const split = SplitText.create(element, {
        type: by,
        mask: by === "lines" ? "lines" : undefined,
        linesClass: "reveal-line",
        // A paragraph may not carry a label, and whole words read well on their own.
        aria: Tag === "h2" ? "auto" : "none",
        autoSplit: by === "lines",
        onSplit: (parts) =>
          by === "lines"
            ? gsap.from(parts.lines, {
                yPercent: 115,
                duration: 0.95,
                stagger: 0.09,
                ease: "power3.out",
                scrollTrigger: { trigger: element, start: "top 88%", once: true },
              })
            : gsap.from(parts.words, {
                opacity: 0.16,
                stagger: 0.1,
                ease: "none",
                scrollTrigger: { trigger: element, start: "top 78%", end: "bottom 52%", scrub: 0.4 },
              }),
      });
      return () => split.revert();
    });
  });
  return (
    <Tag ref={text} className={className}>
      {children}
    </Tag>
  );
}
