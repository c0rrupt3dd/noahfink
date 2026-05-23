import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

gsap.registerPlugin(ScrollTrigger);

export interface ScrollRevealTargets {
  hero: HTMLElement;
  navyGlow: HTMLElement;
}

function getGradientTravel(targets: ScrollRevealTargets) {
  return window.innerHeight + targets.navyGlow.offsetHeight * 0.3;
}

function getScrollSpan(targets: ScrollRevealTargets) {
  return targets.hero.offsetHeight + targets.navyGlow.offsetHeight * 0.5;
}

export function createScrollReveal(targets: ScrollRevealTargets) {
  gsap.set(targets.navyGlow, { y: 0 });

  const timeline = gsap.timeline({
    scrollTrigger: {
      trigger: targets.hero,
      start: "top top",
      end: () => `+=${getScrollSpan(targets)}`,
      scrub: 0.8,
      invalidateOnRefresh: true,
    },
  });

  timeline.to(
    targets.navyGlow,
    {
      y: () => -getGradientTravel(targets),
      ease: "none",
    },
    0,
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
