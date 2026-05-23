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

export function createHorizontalScroll(targets: HorizontalScrollTargets) {
  gsap.set(targets.track, { x: 0 });

  const cardCount = getCardCount(targets.track);
  const scrollTriggerConfig: ScrollTrigger.Vars = {
    trigger: targets.section,
    start: "top top",
    end: () => `+=${getHorizontalDistance(targets.track)}`,
    pin: true,
    scrub: 0.6,
    invalidateOnRefresh: true,
    anticipatePin: 1,
  };

  if (cardCount > 1) {
    scrollTriggerConfig.snap = {
      snapTo: "labels",
      duration: { min: 0.22, max: 0.48 },
      delay: 0.06,
      ease: "power2.inOut",
      inertia: false,
    };
  }

  const timeline = gsap.timeline({
    scrollTrigger: scrollTriggerConfig,
  });

  if (cardCount > 1) {
    for (let index = 0; index < cardCount; index += 1) {
      timeline.addLabel(`card-${index}`, index / (cardCount - 1));
    }
  }

  timeline.to(targets.track, {
    x: () => -getHorizontalDistance(targets.track),
    ease: "none",
    duration: 1,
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
