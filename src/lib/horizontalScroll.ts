import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

gsap.registerPlugin(ScrollTrigger);

export interface HorizontalScrollTargets {
  section: HTMLElement;
  track: HTMLElement;
}

export function createHorizontalScroll(targets: HorizontalScrollTargets) {
  const getDistance = () => {
    const overflow = targets.track.scrollWidth - window.innerWidth;
    return overflow > 0 ? -overflow : 0;
  };

  gsap.set(targets.track, { x: 0 });

  const timeline = gsap.timeline({
    scrollTrigger: {
      trigger: targets.section,
      start: "top top",
      end: () => `+=${Math.max(targets.track.scrollWidth, window.innerWidth)}`,
      pin: true,
      scrub: 0.85,
      invalidateOnRefresh: true,
      anticipatePin: 1,
    },
  });

  timeline.to(targets.track, {
    x: getDistance,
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
