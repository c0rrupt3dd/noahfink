import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

export interface ScrollRevealTargets {
  hero: HTMLElement;
  navyGlow: HTMLElement;
  track: HTMLElement;
  nameStage: HTMLElement;
}

const GRADIENT_HEIGHT_START = "38%";
const GRADIENT_HEIGHT_END = "100%";

function getHorizontalDistance(track: HTMLElement) {
  return Math.max(0, track.scrollWidth - window.innerWidth);
}

export function createScrollReveal(targets: ScrollRevealTargets) {
  const horizontalDistance = () => getHorizontalDistance(targets.track);
  const scrollLength = () =>
    horizontalDistance() + window.innerHeight * 0.42;

  gsap.set(targets.navyGlow, { height: GRADIENT_HEIGHT_START });
  gsap.set(targets.track, { x: 0 });

  const timeline = gsap.timeline({
    scrollTrigger: {
      trigger: targets.hero,
      start: "top top",
      end: () => `+=${scrollLength()}`,
      pin: true,
      scrub: 0.85,
      invalidateOnRefresh: true,
      anticipatePin: 1,
    },
  });

  timeline.to(
    targets.navyGlow,
    {
      height: GRADIENT_HEIGHT_END,
      ease: "power2.in",
    },
    0,
  );

  timeline.to(
    targets.nameStage,
    {
      opacity: 0,
      y: -48,
      ease: "power2.in",
    },
    0,
  );

  timeline.to(
    targets.track,
    {
      x: () => -horizontalDistance(),
      ease: "none",
    },
    0.34,
  );

  return () => {
    timeline.scrollTrigger?.kill();
    timeline.kill();
    gsap.set(targets.navyGlow, { clearProps: "height" });
    gsap.set(targets.track, { clearProps: "x" });
    gsap.set(targets.nameStage, { clearProps: "opacity,y" });
  };
}

export function refreshScrollReveal() {
  ScrollTrigger.refresh();
}
