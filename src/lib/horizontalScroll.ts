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

function getCardCount(track: HTMLElement) {
  return track.children.length;
}

function getStickyProgress(progress: number, cardCount: number) {
  if (cardCount <= 1) {
    return 0;
  }

  const maxIndex = cardCount - 1;
  const rawIndex = progress * maxIndex;
  const index = Math.min(Math.floor(rawIndex), maxIndex - 1);
  const localProgress = rawIndex - index;
  const hold = 0.62;

  if (localProgress < hold) {
    return index / maxIndex;
  }

  const transitionProgress = (localProgress - hold) / (1 - hold);
  const easedProgress = gsap.parseEase("power2.inOut")(transitionProgress);

  return (index + easedProgress) / maxIndex;
}

export function createHorizontalScroll(targets: HorizontalScrollTargets) {
  gsap.set(targets.track, { x: 0 });

  const cardCount = getCardCount(targets.track);
  const setTrackX = gsap.quickSetter(targets.track, "x", "px");

  const scrollTrigger = ScrollTrigger.create({
    trigger: targets.section,
    start: "top top",
    end: () => `+=${getHorizontalDistance(targets.track)}`,
    pin: true,
    invalidateOnRefresh: true,
    anticipatePin: 1,
    onUpdate: (self) => {
      const stickyProgress = getStickyProgress(self.progress, cardCount);
      setTrackX(-getHorizontalDistance(targets.track) * stickyProgress);
    },
  });

  return () => {
    scrollTrigger.kill();
    gsap.set(targets.track, { clearProps: "x" });
  };
}

export function refreshHorizontalScroll() {
  ScrollTrigger.refresh();
}
