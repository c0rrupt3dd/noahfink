import { ScrollTrigger } from "gsap/ScrollTrigger";

export interface ScrollRevealTargets {
  hero: HTMLElement;
  navyGlow: HTMLElement;
}

export function createScrollReveal(_targets: ScrollRevealTargets) {
  return () => {};
}

export function refreshScrollReveal() {
  ScrollTrigger.refresh();
}
