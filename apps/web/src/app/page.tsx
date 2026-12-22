import { InlaySteps } from "@/components/animations/inlay-steps";
import { SmoothScroll } from "@/components/animations/smooth-scroll";
import { Hero } from "@/components/home/hero";
import { AccountLink, StartLink } from "@/components/home/start-link";
import { Logo } from "@/components/logo";
import { API_URL } from "@/lib/api";
import { foodImages } from "@/lib/food-images";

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

const RULES = [
  {
    term: "Diet and allergies",
    text: "Dishes that don’t fit your profile can’t enter your cart, no matter what the AI suggests. If an allergy can’t be checked, nothing is let through.",
  },
  { term: "Over ₹2,000", text: "You confirm twice. The same goes for anything above the budget you set." },
  {
    term: "One yes, one order",
    text: "Each confirmation works once and only for the exact cart you saw. A double tap or a dropped connection can’t order again.",
  },
  {
    term: "Real menus only",
    text: "3,000 dishes from 120 restaurants in six cities, with their own prices, ratings and allergens. Genie can’t order a dish it hasn’t looked up.",
  },
];

export default function Home() {
  return (
    <>
      <SmoothScroll />
      <header className="absolute inset-x-0 top-0 z-10 flex h-16 items-center justify-between px-4 sm:px-8 lg:px-12">
        <Logo />
        <AccountLink />
      </header>
      <main>
        <Hero />

        <section
          id="how"
          className="grid gap-12 px-4 py-24 sm:px-8 lg:grid-cols-[1fr_1.1fr] lg:gap-20 lg:px-12 lg:py-40"
        >
          <h2 className="display self-start text-4xl sm:text-5xl lg:sticky lg:top-24 lg:text-6xl">
            From craving to doorstep
          </h2>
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

        <section className="bg-card px-4 py-24 sm:px-8 lg:px-12 lg:py-32">
          <h2 className="display max-w-4xl text-4xl sm:text-5xl lg:text-6xl">
            The rules hold, even when the AI is wrong
          </h2>
          <dl className="mt-14 divide-y border-y lg:mt-20">
            {RULES.map((rule) => (
              <div key={rule.term} className="grid gap-2 py-7 lg:grid-cols-[1fr_1.4fr] lg:gap-12 lg:py-9">
                <dt className="text-2xl font-semibold">{rule.term}</dt>
                <dd className="max-w-xl text-lg text-pretty text-muted-foreground">{rule.text}</dd>
              </div>
            ))}
          </dl>
        </section>

        <section className="grid items-center gap-10 px-4 py-24 sm:px-8 lg:grid-cols-2 lg:gap-20 lg:px-12 lg:py-32">
          <div>
            <h2 className="display text-4xl sm:text-5xl">Bring your own AI</h2>
            <p className="mt-5 max-w-lg text-lg text-pretty text-muted-foreground">
              Twiggy speaks MCP, the open standard AI apps use to reach tools. Point any client that can send a request
              header at this address, and the same eight tools and the same rules apply.
            </p>
          </div>
          <pre className="overflow-x-auto rounded-xl border bg-card p-5 text-sm leading-relaxed text-silver">
            {`POST ${API_URL}/mcp\nAuthorization: Bearer <your token>`}
          </pre>
        </section>

        <section className="px-4 pt-16 pb-28 text-center sm:px-8 lg:pt-24 lg:pb-40">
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
        </section>
      </main>
      <footer className="flex flex-col gap-2 border-t px-4 py-8 text-sm text-muted-foreground sm:px-8 lg:flex-row lg:justify-between lg:gap-12 lg:px-12">
        <p>Twiggy Genie is a demonstration. No payment is taken and no food is delivered.</p>
        {foodImages("hyderabadi-chicken-biryani") && (
          <p>Food images are illustrations made with AI, not photographs of restaurant dishes.</p>
        )}
      </footer>
    </>
  );
}
