import { InlaySteps } from "@/components/animations/inlay-steps";
import { ScrollReveal } from "@/components/animations/ScrollReveal";
import { SmoothScroll } from "@/components/animations/smooth-scroll";
import { SpinOnScroll } from "@/components/animations/SpinOnScroll";
import { TextReveal } from "@/components/animations/TextReveal";
import { Bowl } from "@/components/food/bowl";
import { AskExamples } from "@/components/home/ask-examples";
import { Hero } from "@/components/home/hero";
import { RulesBento } from "@/components/home/rules-bento";
import { SiteFooter } from "@/components/home/site-footer";
import { SiteHeader } from "@/components/home/site-header";
import { StartLink } from "@/components/home/start-link";
import { TasteDemo } from "@/components/home/taste-demo";

const STEPS = [
  {
    title: "You ask",
    text: "A dish, a mood, a price, a time. “Something light in 40 minutes” is enough. If it isn’t, Genie asks one short question.",
    tools: ["search_restaurants", "get_menu"],
  },
  {
    title: "Genie fills the cart",
    text: "It searches open restaurants in your city and picks a match. You watch each step, and can change anything yourself.",
    tools: ["add_to_cart", "view_cart"],
  },
  {
    title: "You check and confirm",
    text: "You see every dish, the total and the delivery time. One tap orders it. Expensive orders need a second.",
    tools: ["preview_order", "place_order"],
  },
  {
    title: "You follow it home",
    text: "Placed, cooking, on the way, delivered. Changed your mind? Cancel until the kitchen starts.",
    tools: ["track_order", "cancel_order"],
  },
];

const FACTS = [
  { figure: "3,000", label: "dishes" },
  { figure: "120", label: "restaurants" },
  { figure: "6", label: "cities" },
];

export default function Home() {
  return (
    <>
      <SmoothScroll />
      <SiteHeader />
      <main>
        <Hero />

        <section className="px-4 py-28 sm:px-8 lg:px-12 lg:py-44" aria-label="What Twiggy Genie is">
          <TextReveal as="p" by="words" className="display max-w-[22ch] text-[clamp(2.25rem,5.4vw,5.5rem)]">
            Most food apps give you a list to scroll. Genie gives you dinner that fits, then waits for your yes.
          </TextReveal>
          <ScrollReveal>
            <dl className="mt-16 flex justify-between gap-6 sm:justify-start sm:gap-x-20 lg:mt-24 lg:justify-end lg:gap-x-24">
              {FACTS.map(({ figure, label }) => (
                <div key={label} data-reveal className="flex flex-col-reverse">
                  <dt className="text-muted-foreground">{label}</dt>
                  <dd className="display tabular text-4xl text-silver sm:text-5xl lg:text-6xl">{figure}</dd>
                </div>
              ))}
            </dl>
          </ScrollReveal>
        </section>

        <section
          id="how"
          className="grid gap-12 px-4 pb-24 sm:px-8 lg:grid-cols-[1fr_1.1fr] lg:gap-20 lg:px-12 lg:pb-40"
        >
          <TextReveal className="display self-start text-4xl sm:text-5xl lg:sticky lg:top-24 lg:text-6xl">
            From craving to doorstep
          </TextReveal>
          <InlaySteps>
            <ol className="space-y-14 pl-8 lg:space-y-24 lg:pl-12">
              {STEPS.map((step) => (
                <li key={step.title} data-step>
                  <h3 className="text-2xl font-semibold sm:text-3xl">{step.title}</h3>
                  <p className="mt-3 max-w-lg text-lg text-pretty text-muted-foreground">{step.text}</p>
                  <p className="mt-4 flex flex-wrap gap-x-4 gap-y-1 text-sm text-silver">
                    {step.tools.map((tool) => (
                      <code key={tool}>{tool}</code>
                    ))}
                  </p>
                </li>
              ))}
            </ol>
          </InlaySteps>
        </section>

        <section id="taste" className="bg-card px-4 py-24 sm:px-8 lg:px-12 lg:py-32">
          <TextReveal className="display max-w-4xl text-4xl sm:text-5xl lg:text-6xl">
            Tell it once, and it never forgets
          </TextReveal>
          <p className="mt-5 mb-12 max-w-xl text-lg text-pretty text-muted-foreground lg:mb-16">
            Try it on twelve dishes from the real menu. What doesn’t fit is never offered, and you can see why.
          </p>
          <TasteDemo />
        </section>

        <AskExamples />
        <RulesBento />

        <section className="relative overflow-hidden px-4 pt-28 text-center sm:px-8 lg:pt-40">
          <h2>
            <span
              lang="te"
              className="block font-telugu text-[clamp(3rem,10vw,9rem)] leading-tight font-bold text-silver"
            >
              ఆకలిగా ఉందా?
            </span>
            <span className="mt-2 block text-xl text-muted-foreground">That’s Telugu for “Hungry?”</span>
          </h2>
          <div className="mt-9">
            <StartLink />
          </div>
          {/* Only the top half of the bowl shows. The footer covers the rest. */}
          <div className="mx-auto mt-16 h-[min(42vw,19rem)] w-[min(84vw,38rem)] lg:mt-20">
            <SpinOnScroll>
              <Bowl sizes="(min-width: 46rem) 38rem, 84vw" className="w-full" />
            </SpinOnScroll>
          </div>
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
