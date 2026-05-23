import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

export interface ScrollRevealTargets {
  hero: HTMLElement;
  navyGlow: HTMLElement;
}

const GRADIENT_SCALE_START = 0.38;
const GRADIENT_SCALE_END = 1;

export function createScrollReveal(targets: ScrollRevealTargets) {
  gsap.set(targets.navyGlow, {
    scaleY: GRADIENT_SCALE_START,
    transformOrigin: "50% 100%",
  });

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
      scaleY: GRADIENT_SCALE_END,
      ease: "power2.in",
    },
    0,
  );

  timeline.to(
    targets.navyGlow,
    {
      opacity: 0,
      ease: "power2.in",
    },
    0.72,
  );

  return () => {
    timeline.scrollTrigger?.kill();
    timeline.kill();
    gsap.set(targets.navyGlow, { clearProps: "scaleY,opacity,transformOrigin" });
  };
}

export function refreshScrollReveal() {
  ScrollTrigger.refresh();
}
