import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

export interface ScrollRevealTargets {
  hero: HTMLElement;
  navyGlow: HTMLElement;
}

const BLUR_MARGIN = 72;

function getGradientTravel(targets: ScrollRevealTargets) {
  return window.innerHeight + targets.navyGlow.offsetHeight * 0.35 + BLUR_MARGIN;
}

function getScrollSpan(targets: ScrollRevealTargets) {
  return targets.hero.offsetHeight + targets.navyGlow.offsetHeight * 0.55;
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

  timeline.to(
    targets.navyGlow,
    {
      opacity: 0,
      ease: "power2.in",
    },
    0.82,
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
