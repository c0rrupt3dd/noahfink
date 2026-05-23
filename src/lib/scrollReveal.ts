import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

export interface ScrollRevealTargets {
  hero: HTMLElement;
  navyGlow: HTMLElement;
}

const GRADIENT_HEIGHT_START = "62%";
const GRADIENT_HEIGHT_END = "100%";

export function createScrollReveal(targets: ScrollRevealTargets) {
  gsap.set(targets.navyGlow, { height: GRADIENT_HEIGHT_START });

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
      height: GRADIENT_HEIGHT_END,
      ease: "power1.out",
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
    gsap.set(targets.navyGlow, { clearProps: "height,opacity" });
  };
}

export function refreshScrollReveal() {
  ScrollTrigger.refresh();
}
