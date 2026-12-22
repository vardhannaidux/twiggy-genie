"use client";

import { useGSAP } from "@gsap/react";
import { useRef, type ReactNode } from "react";

import type { FoodView } from "@/lib/food-images";
import { cn } from "@/lib/utils";

import { buildFoodSequence } from "./food-sequence-timeline";

type Props = {
  /** The scenes in order. They may show one dish from several angles, or a different dish each. */
  views: FoodView[];
  /** One caption for each view. The first is shown on arrival and holds the page heading. */
  captions: ReactNode[];
};

/**
 * Full-screen food that changes scene as the page scrolls.
 * With reduced motion the first view stays still and the others follow as ordinary pictures.
 */
export function FoodImageSequence({ views: all, captions }: Props) {
  const section = useRef<HTMLElement>(null);
  useGSAP(() => buildFoodSequence(section.current!), { scope: section });
  const views = all.slice(0, captions.length);

  return (
    <>
      <section
        ref={section}
        className="relative motion-reduce:h-auto!"
        style={{ height: `${views.length * 105}svh` }}
        aria-label="Introduction"
      >
        <div className="sticky top-0 h-svh min-h-[34rem] overflow-hidden motion-reduce:relative">
          <div className="settle-in absolute inset-0">
            <div data-pointer className="absolute inset-0">
              {views.map((view, index) => (
                <Picture
                  key={view.desktop}
                  view={view}
                  first={index === 0}
                  className={cn(
                    "absolute inset-x-0 top-0 w-full object-cover will-change-transform max-lg:aspect-[4/5] max-lg:h-auto max-lg:mask-b-from-65% max-lg:portrait:max-h-[78svh] lg:inset-0 lg:h-full",
                    index > 0 && "invisible opacity-0 motion-reduce:hidden",
                  )}
                />
              ))}
            </div>
          </div>
          <div className="absolute inset-0 bg-linear-to-t from-background from-8% via-background/70 via-35% to-transparent to-70% lg:via-background/45" />
          {captions.map((caption, index) => (
            <div
              key={index}
              data-caption
              className={cn(
                "absolute inset-x-0 bottom-0 px-4 pb-8 sm:px-8 lg:px-12 lg:pb-12",
                index > 0 && "invisible opacity-0 motion-reduce:hidden",
              )}
            >
              {caption}
            </div>
          ))}
          <p className="absolute top-18 right-4 rounded-md bg-background/65 px-2 py-1 text-xs text-silver sm:right-8 lg:right-12">
            AI-made illustration
          </p>
          {/* How far through the four views you are. */}
          <span
            className="absolute top-1/2 right-4 h-28 w-px -translate-y-1/2 bg-silver/25 motion-reduce:hidden sm:right-8 lg:right-12"
            aria-hidden
          >
            <span data-progress className="absolute inset-0 origin-top scale-y-0 bg-saffron" />
          </span>
        </div>
      </section>
      <div className="hidden space-y-16 px-4 py-16 motion-reduce:block sm:px-8 lg:px-12">
        {views.slice(1).map((view, index) => (
          <div key={view.desktop} className="grid items-center gap-6 lg:grid-cols-2">
            <Picture view={view} className="w-full rounded-xl" />
            {captions[index + 1]}
          </div>
        ))}
      </div>
    </>
  );
}

export function Picture({
  view,
  first = false,
  frame = true,
  className,
}: {
  view: FoodView;
  first?: boolean;
  frame?: boolean;
  className?: string;
}) {
  return (
    <picture className="contents">
      <source media="(min-width: 64rem)" srcSet={view.desktop} width={1600} height={900} />
      {/* Already AVIF in the two sizes needed, so next/image would only add a server step. */}
      <img
        src={view.mobile}
        alt={view.alt}
        width={900}
        height={1125}
        loading={first ? "eager" : "lazy"}
        fetchPriority={first ? "high" : "low"}
        decoding={first ? "sync" : "async"}
        className={className}
        data-frame={frame ? view.view : undefined}
      />
    </picture>
  );
}
