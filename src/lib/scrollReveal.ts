import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

export interface ScrollRevealTargets {
  hero: HTMLElement;
  navyGlow: HTMLElement;
}

const GRADIENT_SCROLL_LEAD = 1.07;

export function createScrollReveal(targets: ScrollRevealTargets) {
  gsap.set(targets.navyGlow, { y: 0 });

  const timeline = gsap.timeline({
    scrollTrigger: {
      trigger: targets.hero,
      start: "top top",
      end: "bottom top",
      scrub: 0.8,
    },
  });

  timeline.to(
    targets.navyGlow,
    {
      y: () => -targets.hero.offsetHeight * GRADIENT_SCROLL_LEAD,
      ease: "none",
    },
    0,
  );

  timeline.to(
    targets.navyGlow,
    {
      opacity: 0.15,
      ease: "power2.in",
    },
    0.65,
  );

  return () => {
    timeline.scrollTrigger?.kill();
    timeline.kill();
    gsap.set(targets.navyGlow, { clearProps: "y,opacity" });
  };
}

export function refreshScrollReveal() {
  ScrollTrigger.refresh();
}
