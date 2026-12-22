import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

gsap.registerPlugin(ScrollTrigger);
// Phone address bars resize the page while scrolling. Recalculating then would make it jump.
ScrollTrigger.config({ ignoreMobileResize: true });

const MOVE = 1; // One transition, in timeline units.
const HOLD = 0.55; // Time to read before the next one.

type Enter = (timeline: gsap.core.Timeline, from: Element, to: Element, at: number, wide: boolean) => void;

/** Crossfade with a slow turn, as if walking around the bowl. */
const turn: Enter = (tl, from, to, at, wide) => {
  const angle = wide ? 2 : 1;
  tl.to(from, { scale: 1.12, rotation: -angle, xPercent: wide ? -3 : 0, duration: MOVE, ease: "power1.inOut" }, at)
    .fromTo(
      to,
      { autoAlpha: 0, scale: 1.14, rotation: angle, xPercent: wide ? 4 : 0 },
      { autoAlpha: 1, scale: 1.02, rotation: 0, xPercent: 0, duration: MOVE, ease: "power1.inOut" },
      at,
    )
    .set(from, { autoAlpha: 0 }, at + MOVE);
};

/** A round opening, like a lid coming off the pot, while the bowl settles into place. */
const lift: Enter = (tl, from, to, at, wide) => {
  tl.set(to, { autoAlpha: 1 }, at)
    .fromTo(
      to,
      { clipPath: "circle(0% at 50% 50%)", scale: 1.3, rotation: wide ? -16 : -8 },
      { clipPath: "circle(75% at 50% 50%)", scale: 1, rotation: 0, duration: MOVE, ease: "power2.inOut" },
      at,
    )
    .to(from, { scale: 1.12, duration: MOVE, ease: "power1.in" }, at)
    .set(from, { autoAlpha: 0 }, at + MOVE);
};

/** Falls into the bowl until the rice fills the screen. */
const dive: Enter = (tl, from, to, at, wide) => {
  tl.to(from, { scale: wide ? 2.3 : 1.8, duration: MOVE, ease: "power2.in" }, at)
    .fromTo(
      to,
      { autoAlpha: 0, scale: 1.45 },
      { autoAlpha: 1, scale: 1.05, duration: MOVE * 0.65, ease: "power2.out" },
      at + MOVE * 0.45,
    )
    .set(from, { autoAlpha: 0 }, at + MOVE * 1.1)
    .to(to, { scale: 1, duration: HOLD, ease: "none" }, at + MOVE * 1.1);
};

const ENTRANCES = [turn, lift, dive];

/**
 * Builds the scroll-driven story. The caller's section is tall and its stage is sticky, so
 * the pin is plain CSS: nothing jumps when the page loads, and it works with React.
 */
export function buildFoodSequence(section: HTMLElement) {
  const media = gsap.matchMedia();
  media.add({ motion: "(prefers-reduced-motion: no-preference)", wide: "(min-width: 64rem)" }, (context) => {
    const { motion, wide } = context.conditions as { motion: boolean; wide: boolean };
    if (!motion) return;
    const frames = gsap.utils.toArray<HTMLElement>("[data-frame]", section);
    const captions = gsap.utils.toArray<HTMLElement>("[data-caption]", section);
    const tl = gsap.timeline({
      defaults: { ease: "none" },
      scrollTrigger: { trigger: section, start: "top top", end: "bottom bottom", scrub: wide ? 0.6 : 0.3 },
    });

    let at = HOLD * 0.6;
    frames.slice(1).forEach((frame, index) => {
      ENTRANCES[index % ENTRANCES.length](tl, frames[index], frame, at, wide);
      // Words move further than the picture, which gives the scene depth.
      tl.to(captions[index], { autoAlpha: 0, yPercent: -28, duration: MOVE * 0.35, ease: "power1.in" }, at);
      tl.fromTo(
        captions[index + 1],
        { autoAlpha: 0, yPercent: 36 },
        { autoAlpha: 1, yPercent: 0, duration: MOVE * 0.4, ease: "power2.out" },
        at + MOVE * 0.6,
      );
      at += MOVE + HOLD;
    });
    tl.to({}, { duration: HOLD * 0.4 });
  });
  return () => media.revert();
}
