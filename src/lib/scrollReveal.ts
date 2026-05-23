import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

export interface ScrollRevealTargets {
  hero: HTMLElement;
  navyGlow: HTMLElement;
}

const GRADIENT_PARALLAX_LEAD = 0.07;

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
      y: () => -targets.hero.offsetHeight * GRADIENT_PARALLAX_LEAD,
      ease: "none",
    },
    0,
  );

  timeline.to(
    targets.navyGlow,
    {
      opacity: 0.2,
      ease: "power2.in",
    },
    0.75,
  );

  return () => {
    timeline.scrollTrigger?.kill();
    timeline.kill();
    gsap.set(targets.navyGlow, { clearProps: "y" });
  };
}

export function refreshScrollReveal() {
  ScrollTrigger.refresh();
}
