import { Picture } from "@/components/animations/FoodImageSequence";
import { ParallaxSection } from "@/components/animations/ParallaxSection";
import { ScrollReveal } from "@/components/animations/ScrollReveal";
import { TextReveal } from "@/components/animations/TextReveal";
import { foodImages } from "@/lib/food-images";

// Every filter below is a real argument of the search_restaurants tool.
const EXAMPLES = [
  {
    ask: "Spicy biryani under ₹400",
    filters: ["query: biryani", "min_spice: 3", "max_price: 400"],
  },
  {
    ask: "A light dinner in 40 minutes",
    filters: ["cuisine: Healthy", "max_eta_minutes: 40"],
  },
  {
    ask: "Something sweet, no nuts",
    filters: ["cuisine: Desserts", "exclude_allergens: peanut, tree_nut"],
  },
];

/** What people say, and the kind of search Genie turns it into. */
export function AskExamples() {
  const close = foodImages("hyderabadi-chicken-biryani")?.views.find((view) => view.view === "close");
  return (
    <section
      id="ask"
      className="grid items-center gap-14 px-4 py-24 sm:px-8 lg:grid-cols-[0.85fr_1.15fr] lg:gap-20 lg:px-12 lg:py-40"
    >
      {close && (
        <figure>
          <ParallaxSection className="aspect-[4/3] w-full lg:aspect-[4/5]">
            <Picture view={{ ...close, desktop: close.mobile }} frame={false} className="size-full object-cover" />
          </ParallaxSection>
          <figcaption className="mt-3 text-sm text-muted-foreground">Illustration made with AI</figcaption>
        </figure>
      )}
      <div>
        <TextReveal className="display text-4xl sm:text-5xl lg:text-6xl">
          Plain words in, a precise search out
        </TextReveal>
        <ScrollReveal>
          <ol className="mt-12 divide-y border-y">
            {EXAMPLES.map(({ ask, filters }) => (
              <li key={ask} data-reveal className="py-7">
                <p className="text-2xl font-semibold sm:text-3xl">“{ask}”</p>
                <ul className="mt-4 flex flex-wrap gap-2 text-sm text-silver" aria-label="Search filters">
                  {filters.map((filter) => (
                    <li key={filter} className="rounded-md bg-secondary px-2.5 py-1">
                      <code>{filter}</code>
                    </li>
                  ))}
                </ul>
              </li>
            ))}
          </ol>
          <p data-reveal className="mt-6 max-w-lg text-lg text-pretty text-muted-foreground">
            You can speak, or mix Hindi and English. Your saved diet and allergies apply to every search, even when you
            forget to mention them.
          </p>
        </ScrollReveal>
      </div>
    </section>
  );
}
