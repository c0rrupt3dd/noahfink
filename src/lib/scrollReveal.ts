import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

export interface ScrollRevealTargets {
  hero: HTMLElement;
  navyGlow: HTMLElement;
}

const GRADIENT_PARALLAX_MAX = 0.32;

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
      y: () => -targets.hero.offsetHeight * GRADIENT_PARALLAX_MAX,
      ease: "power1.in",
    },
    0,
  );

  timeline.to(
    targets.navyGlow,
    {
      opacity: 0.2,
      ease: "power2.in",
    },
    0.88,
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
