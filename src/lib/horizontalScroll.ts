import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

gsap.registerPlugin(ScrollTrigger);

export interface HorizontalScrollTargets {
  section: HTMLElement;
  track: HTMLElement;
}

function getHorizontalDistance(track: HTMLElement) {
  return Math.max(0, track.scrollWidth - window.innerWidth);
}

export function createHorizontalScroll(targets: HorizontalScrollTargets) {
  gsap.set(targets.track, { x: 0 });

  const timeline = gsap.timeline({
    scrollTrigger: {
      trigger: targets.section,
      start: "top top",
      end: () => `+=${getHorizontalDistance(targets.track)}`,
      pin: true,
      scrub: 0.85,
      invalidateOnRefresh: true,
      anticipatePin: 1,
    },
  });

  timeline.to(targets.track, {
    x: () => -getHorizontalDistance(targets.track),
    ease: "none",
  });

  return () => {
    timeline.scrollTrigger?.kill();
    timeline.kill();
    gsap.set(targets.track, { clearProps: "x" });
  };
}

export function refreshHorizontalScroll() {
  ScrollTrigger.refresh();
}
