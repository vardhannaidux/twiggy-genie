import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

gsap.registerPlugin(ScrollTrigger);
// Phone address bars resize the page while scrolling. Recalculating then would make it jump.
ScrollTrigger.config({ ignoreMobileResize: true });

const MOVES = "(prefers-reduced-motion: no-preference)";

/** Runs an animation only for people who accept motion. Return the result from useGSAP to clean it up. */
export function whenMotionIsOk(animate: () => void | (() => void)) {
  const media = gsap.matchMedia();
  media.add(MOVES, animate);
  return () => media.revert();
}

export { gsap, ScrollTrigger };
