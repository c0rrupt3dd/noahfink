import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

export interface ScrollRevealTargets {
  hero: HTMLElement;
  navyGlow: HTMLElement;
}

export function createScrollReveal(targets: ScrollRevealTargets) {
  const timeline = gsap.timeline({
    scrollTrigger: {
      trigger: targets.hero,
      start: "top top",
      end: "bottom top",
      scrub: 0.6,
    },
  });

  timeline.to(
    targets.navyGlow,
    {
      y: () => -targets.hero.offsetHeight * 1.1,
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
    0.5,
  );

  return () => {
    timeline.scrollTrigger?.kill();
    timeline.kill();
  };
}

export function refreshScrollReveal() {
  ScrollTrigger.refresh();
}
