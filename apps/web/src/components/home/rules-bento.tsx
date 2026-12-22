import type { ReactNode } from "react";

import { Picture } from "@/components/animations/FoodImageSequence";
import { ScrollReveal } from "@/components/animations/ScrollReveal";
import { TextReveal } from "@/components/animations/TextReveal";
import { DishArt } from "@/components/food/dish-art";
import { VegMark } from "@/components/food/veg-mark";
import { API_URL } from "@/lib/api";
import { foodImages } from "@/lib/food-images";
import { cn } from "@/lib/utils";

function Tile({
  title,
  children,
  className,
  art,
}: {
  title: string;
  children: ReactNode;
  className?: string;
  art?: ReactNode;
}) {
  return (
    <div
      data-reveal
      className={cn(
        "group/tile relative flex min-h-64 flex-col justify-end overflow-hidden rounded-xl border bg-background p-6 transition-colors duration-300 hover:border-silver/40 lg:p-8",
        className,
      )}
    >
      {art}
      <h3 className="relative text-2xl font-semibold text-balance">{title}</h3>
      <div className="relative mt-2 max-w-lg text-pretty text-muted-foreground">{children}</div>
    </div>
  );
}

const Figure = ({ children }: { children: ReactNode }) => (
  <p className="display tabular mb-auto pb-8 text-6xl text-saffron lg:text-7xl" aria-hidden>
    {children}
  </p>
);

export function RulesBento() {
  const side = foodImages("hyderabadi-chicken-biryani")?.views.find((view) => view.view === "side");
  return (
    <section id="rules" className="bg-card px-4 py-24 sm:px-8 lg:px-12 lg:py-32">
      <TextReveal className="display max-w-4xl text-4xl sm:text-5xl lg:text-6xl">
        The rules hold, even when the AI is wrong
      </TextReveal>
      <ScrollReveal className="mt-12 grid gap-3 lg:mt-16 lg:grid-cols-12 lg:gap-4">
        <Tile
          title="One yes, one order"
          className="min-h-96 lg:col-span-7 lg:row-span-2"
          art={
            side && (
              <>
                <Picture
                  view={{ ...side, alt: "" }}
                  frame={false}
                  className="absolute inset-0 size-full object-cover transition-transform duration-1000 group-hover/tile:scale-105"
                />
                <span className="absolute inset-0 bg-linear-to-t from-background via-background/55 via-30% to-transparent to-65%" />
              </>
            )
          }
        >
          <p className="text-foreground">
            Each confirmation works once, and only for the exact cart you saw. A double tap or a dropped connection
            can’t order again.
          </p>
        </Tile>
        <Tile title="Expensive orders ask twice" className="lg:col-span-5" art={<Figure>₹2,000</Figure>}>
          <p>Above this, or above the budget you set, one yes is not enough.</p>
        </Tile>
        <Tile
          title="Your allergies come first"
          className="lg:col-span-5"
          art={
            <p className="mb-auto flex gap-3 pb-8 [&_svg]:size-10">
              <VegMark type="veg" />
              <VegMark type="egg" />
              <VegMark type="nonveg" />
            </p>
          }
        >
          <p>
            Dishes that don’t fit can’t enter your cart, whatever the AI suggests. If an allergy can’t be checked,
            nothing is let through.
          </p>
        </Tile>
        <Tile
          title="Real menus only"
          className="lg:col-span-4"
          art={
            <p className="mb-auto flex gap-2 pb-8">
              {["Masala Dosa", "Veg Thali", "Prawn Curry", "Gulab Jamun"].map((name) => (
                <DishArt key={name} name={name} className="bg-card" />
              ))}
            </p>
          }
        >
          <p>
            Every price, rating and allergen comes from the restaurant’s own menu. Genie can’t order one it hasn’t
            looked up.
          </p>
        </Tile>
        <Tile
          title="Bring your own AI"
          className="lg:col-span-8"
          art={
            <pre className="mb-auto overflow-x-auto pb-8 text-sm leading-relaxed text-silver" tabIndex={0}>
              {`POST ${API_URL}/mcp\nAuthorization: Bearer <your token>`}
            </pre>
          }
        >
          <p>
            Twiggy speaks MCP, the open standard AI apps use to reach tools. Any client that can send a request header
            gets the same eight tools and the same rules.
          </p>
        </Tile>
      </ScrollReveal>
    </section>
  );
}
