import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

gsap.registerPlugin(ScrollTrigger);

export interface CardApproachParallaxTargets {
  section: HTMLElement;
  viewport: HTMLElement;
}

const CARD_PARALLAX_LEAD = 0.62;

export function createCardApproachParallax(targets: CardApproachParallaxTargets) {
  const getLead = () => window.innerHeight * CARD_PARALLAX_LEAD;

  gsap.set(targets.viewport, { y: getLead() });

  const timeline = gsap.timeline({
    scrollTrigger: {
      trigger: targets.section,
      start: "top bottom",
      end: "top 12%",
      scrub: 1.1,
      invalidateOnRefresh: true,
    },
  });

  timeline.to(targets.viewport, {
    y: 0,
    ease: "power2.inOut",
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
