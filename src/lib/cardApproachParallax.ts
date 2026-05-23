import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

gsap.registerPlugin(ScrollTrigger);

export interface CardApproachParallaxTargets {
  section: HTMLElement;
  viewport: HTMLElement;
}

const CARD_PARALLAX_LEAD = 0.34;

export function createCardApproachParallax(targets: CardApproachParallaxTargets) {
  const getLead = () => window.innerHeight * CARD_PARALLAX_LEAD;

  gsap.set(targets.viewport, { y: getLead() });

  const timeline = gsap.timeline({
    scrollTrigger: {
      trigger: targets.section,
      start: "top bottom",
      end: "top top",
      scrub: 0.8,
      invalidateOnRefresh: true,
    },
  });

  timeline.to(targets.viewport, {
    y: 0,
    ease: "power2.out",
  });

  return () => {
    timeline.scrollTrigger?.kill();
    timeline.kill();
    gsap.set(targets.viewport, { clearProps: "y" });
  };
}

export function refreshCardApproachParallax() {
  ScrollTrigger.refresh();
}
