import { Picture } from "@/components/animations/FoodImageSequence";
import { Bowl } from "@/components/food/bowl";
import { Logo } from "@/components/logo";
import { foodImages } from "@/lib/food-images";

/** The form beside the dish on large screens. On small ones the bowl peeks in from the corner. */
export default function AuthLayout({ children }: { children: React.ReactNode }) {
  const top = foodImages("hyderabadi-chicken-biryani")?.views.find((view) => view.view === "top");
  return (
    <div className="relative grid min-h-dvh overflow-x-clip lg:grid-cols-[minmax(0,1fr)_minmax(0,1.05fr)]">
      <Bowl
        sizes="(min-width: 64rem) 1px, 14rem"
        className="settle-in absolute -top-20 -right-20 size-52 rotate-45 sm:size-64 lg:hidden"
      />
      <div className="relative mx-auto w-full max-w-xl px-4 py-5 sm:px-6 lg:px-10">
        <Logo />
        <main className="py-12 sm:py-16">{children}</main>
      </div>
      {top && (
        <aside className="relative hidden bg-card lg:block" aria-label="About the picture">
          <div className="sticky top-0 h-dvh overflow-hidden">
            <Picture view={{ ...top, alt: "" }} frame={false} className="settle-in size-full object-cover" />
            <div className="absolute inset-0 bg-linear-to-r from-background to-transparent to-45%" />
            <p className="absolute right-6 bottom-6 rounded-md bg-background/65 px-2 py-1 text-xs text-silver">
              AI-made illustration
            </p>
          </div>
        </aside>
      )}
    </div>
  );
}
