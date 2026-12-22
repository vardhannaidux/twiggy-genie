"use client";

import { useGSAP } from "@gsap/react";
import { Observer } from "gsap/Observer";
import { Menu } from "lucide-react";
import { useState } from "react";

import { gsap } from "@/components/animations/motion";
import { Logo } from "@/components/logo";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetDescription, SheetTitle } from "@/components/ui/sheet";
import { cn } from "@/lib/utils";

import { AccountLink, StartLink } from "./start-link";

const SECTIONS = [
  { href: "#how", label: "How it works" },
  { href: "#taste", label: "Your taste" },
  { href: "#ask", label: "What to ask" },
  { href: "#rules", label: "Safety" },
];

/** Steps aside while you read down the page and returns as soon as you scroll up. */
export function SiteHeader() {
  const [away, setAway] = useState(false);
  const [solid, setSolid] = useState(false);
  const [open, setOpen] = useState(false);
  useGSAP(() => {
    gsap.registerPlugin(Observer);
    const watch = Observer.create({
      target: window,
      type: "scroll",
      tolerance: 8,
      onChangeY: ({ deltaY }) => {
        setAway(deltaY > 0 && scrollY > innerHeight * 0.4);
        setSolid(scrollY > innerHeight * 0.4);
      },
    });
    return () => watch.kill();
  });
  return (
    <header
      className={cn(
        "fixed inset-x-0 top-0 z-40 border-b border-transparent transition-[translate,background-color,border-color] duration-300 focus-within:translate-y-0",
        solid && "border-border bg-background/85 backdrop-blur-md",
        away && "-translate-y-full",
      )}
    >
      <div className="flex h-16 items-center justify-between gap-4 px-4 sm:px-8 lg:px-12">
        <Logo />
        <nav aria-label="Sections" className="hidden items-center gap-1 lg:flex">
          {SECTIONS.map(({ href, label }) => (
            <a
              key={href}
              href={href}
              className="group/link relative rounded-md px-3 py-2 text-[0.95rem] font-medium outline-none focus-visible:ring-3 focus-visible:ring-ring/50"
            >
              {label}
              <span className="absolute inset-x-3 bottom-1 h-px origin-left scale-x-0 bg-saffron transition-transform duration-300 group-hover/link:scale-x-100" />
            </a>
          ))}
        </nav>
        <div className="flex items-center gap-1">
          <AccountLink />
          <Button variant="ghost" size="icon" className="lg:hidden" aria-label="Menu" onClick={() => setOpen(true)}>
            <Menu className="size-5" />
          </Button>
        </div>
      </div>
      <Sheet open={open} onOpenChange={setOpen}>
        <SheetContent side="top" className="gap-0 px-4 pt-16 pb-8 text-base">
          <SheetTitle className="sr-only">Menu</SheetTitle>
          <SheetDescription className="sr-only">Sections of this page</SheetDescription>
          <nav aria-label="Sections" className="mb-7 divide-y">
            {SECTIONS.map(({ href, label }) => (
              <a key={href} href={href} onClick={() => setOpen(false)} className="display block py-4 text-3xl">
                {label}
              </a>
            ))}
          </nav>
          <StartLink />
        </SheetContent>
      </Sheet>
    </header>
  );
}
