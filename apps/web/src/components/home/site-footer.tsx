import Link from "next/link";

import { Logo } from "@/components/logo";
import { foodImages } from "@/lib/food-images";

const GROUPS = [
  {
    title: "Learn",
    links: [
      { href: "#how", label: "How it works" },
      { href: "#taste", label: "Your taste" },
      { href: "#ask", label: "What to ask" },
      { href: "#rules", label: "Safety" },
    ],
  },
  {
    title: "Order",
    links: [
      { href: "/genie", label: "Ask Genie" },
      { href: "/menu", label: "Browse the menu" },
      { href: "/orders", label: "Track an order" },
    ],
  },
  {
    title: "Account",
    links: [
      { href: "/signup", label: "Sign up" },
      { href: "/login", label: "Log in" },
      { href: "/profile", label: "Diet and budget" },
    ],
  },
];

export function SiteFooter() {
  return (
    <footer className="relative border-t bg-background px-4 pt-14 pb-10 sm:px-8 lg:px-12">
      <div className="grid gap-12 lg:grid-cols-[1.4fr_2fr]">
        <div>
          <Logo />
          <p className="mt-4 max-w-xs text-pretty text-muted-foreground">
            A demonstration. No payment is taken and no food is delivered.
          </p>
        </div>
        <div className="grid grid-cols-2 gap-10 sm:grid-cols-3">
          {GROUPS.map(({ title, links }) => (
            <nav key={title} aria-label={title}>
              <h2 className="font-semibold">{title}</h2>
              <ul className="mt-2">
                {links.map(({ href, label }) => (
                  <li key={href}>
                    <Link
                      href={href}
                      prefetch={false}
                      className="inline-block rounded-sm py-1.5 text-muted-foreground transition-colors outline-none hover:text-foreground focus-visible:ring-3 focus-visible:ring-ring/50"
                    >
                      {label}
                    </Link>
                  </li>
                ))}
              </ul>
            </nav>
          ))}
        </div>
      </div>
      {foodImages("hyderabadi-chicken-biryani") && (
        <p className="mt-12 border-t pt-6 text-sm text-muted-foreground">
          Food images are illustrations made with AI, not photographs of restaurant dishes.
        </p>
      )}
    </footer>
  );
}
