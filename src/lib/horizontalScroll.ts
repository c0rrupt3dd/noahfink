import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

gsap.registerPlugin(ScrollTrigger);

export interface HorizontalScrollTargets {
  section: HTMLElement;
  track: HTMLElement;
}

const SETTLE_RATIO = 0.08;

function getSlideCount(track: HTMLElement) {
  return track.children.length;
}

function getHorizontalDistance(track: HTMLElement) {
  const slideCount = getSlideCount(track);

  if (slideCount <= 1) {
    return 0;
  }

  return (slideCount - 1) * window.innerWidth;
}

function getSettleDistance() {
  return window.innerHeight * SETTLE_RATIO;
}

function getTotalScrollDistance(track: HTMLElement) {
  return getSettleDistance() + getHorizontalDistance(track);
}

export function createHorizontalScroll(targets: HorizontalScrollTargets) {
  gsap.set(targets.track, { x: 0 });

  const timeline = gsap.timeline({
    scrollTrigger: {
      trigger: targets.section,
      start: "top top",
      end: () => `+=${getTotalScrollDistance(targets.track)}`,
      pin: true,
      scrub: 1.35,
      invalidateOnRefresh: true,
      anticipatePin: 0,
    },
  });

  timeline.to(
    targets.track,
    {
      x: 0,
      duration: () => getSettleDistance() / getTotalScrollDistance(targets.track),
      ease: "none",
    },
    0,
  );

  timeline.to(
    targets.track,
    {
      x: () => -getHorizontalDistance(targets.track),
      duration: () =>
        getHorizontalDistance(targets.track) /
        getTotalScrollDistance(targets.track),
      ease: "power2.inOut",
    },
  );

  return () => {
    timeline.scrollTrigger?.kill();
    timeline.kill();
    gsap.set(targets.track, { clearProps: "x" });
  };
}

export function refreshHorizontalScroll() {
  ScrollTrigger.refresh();
}
