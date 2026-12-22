import type { ReactNode } from "react";

import { FoodImageSequence } from "@/components/animations/FoodImageSequence";
import { HeroAnimation } from "@/components/animations/HeroAnimation";
import { Mark } from "@/components/logo";
import { buttonVariants } from "@/components/ui/button";
import { foodImages } from "@/lib/food-images";
import { cn } from "@/lib/utils";

import { StartLink } from "./start-link";

function Caption({ title, children, main = false }: { title: string; children: ReactNode; main?: boolean }) {
  const Heading = main ? "h1" : "h2";
  return (
    <div className="flex flex-col gap-5 lg:flex-row lg:items-end lg:justify-between lg:gap-16">
      <Heading className={cn("display max-w-[17ch] text-[clamp(2.5rem,5.6vw,6rem)]", main && "rise-in")}>
        {title}
      </Heading>
      <div
        className={cn("max-w-sm shrink-0 text-lg text-pretty lg:pb-2", main && "rise-in")}
        style={main ? { animationDelay: "120ms" } : undefined}
      >
        {children}
      </div>
    </div>
  );
}

const captions = [
  <Caption key="ask" main title="Say what you’re hungry for">
    <p>Genie finds a real dish that fits your diet, allergies and budget. You say yes, it orders.</p>
    <div className="mt-5 flex flex-wrap gap-2">
      <StartLink />
      <a href="#how" className={buttonVariants({ variant: "ghost", size: "lg" })}>
        How it works
      </a>
    </div>
  </Caption>,
  <Caption key="talk" title="“Spicy, under ₹300, no peanuts”">
    <p>Talk the way you’d talk to a friend. Price, time and allergy limits you mention are kept for the whole chat.</p>
  </Caption>,
  <Caption key="check" title="Checked from every angle">
    <p>Your diet and allergies are checked when a dish enters the cart, when you review it, and again as you order.</p>
  </Caption>,
  <Caption key="yes" title="Nothing moves until you say yes">
    <p>You see the dishes, the total and the delivery time first. The AI has no way to place an order by itself.</p>
  </Caption>,
];

export function Hero() {
  const images = foodImages("hyderabadi-chicken-biryani");
  if (images) {
    return (
      <HeroAnimation>
        <FoodImageSequence images={images} captions={captions} />
      </HeroAnimation>
    );
  }
  return (
    <section
      className="relative flex min-h-svh items-end overflow-hidden px-4 pt-28 pb-8 sm:px-8 lg:px-12 lg:pb-12"
      aria-label="Introduction"
    >
      <Mark className="absolute top-1/2 right-[-6%] size-[min(90vw,46rem)] -translate-y-3/5 text-card" />
      <div className="relative w-full">{captions[0]}</div>
    </section>
  );
}
