import gsap from "gsap";
import { ScrollSmoother } from "gsap/ScrollSmoother";
import { ScrollTrigger } from "gsap/ScrollTrigger";

gsap.registerPlugin(ScrollTrigger, ScrollSmoother);

export function initSmoothScroll() {
  const smoother = ScrollSmoother.create({
    wrapper: "#smooth-wrapper",
    content: "#smooth-content",
    smooth: 1.35,
    smoothTouch: 0.12,
    normalizeScroll: true,
    effects: true,
  });

  return () => {
    smoother.kill();
  };
}

export function refreshSmoothScroll() {
  ScrollTrigger.refresh();
}
