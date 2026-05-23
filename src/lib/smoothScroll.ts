import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

gsap.registerPlugin(ScrollTrigger);

const EASE = 0.1;

export function initSmoothScroll() {
  let target = window.scrollY;
  let current = window.scrollY;
  let maxScroll = 0;

  const measure = () => {
    maxScroll = Math.max(
      0,
      document.documentElement.scrollHeight - window.innerHeight,
    );
    target = gsap.utils.clamp(0, maxScroll, target);
  };

  const setTarget = (next: number) => {
    target = gsap.utils.clamp(0, maxScroll, next);
  };

  const onWheel = (event: WheelEvent) => {
    event.preventDefault();
    setTarget(target + event.deltaY);
  };

  const onScroll = () => {
    if (Math.abs(window.scrollY - current) > 1.5) {
      target = window.scrollY;
      current = window.scrollY;
    }
  };

  const tick = () => {
    const delta = target - current;
    if (Math.abs(delta) < 0.15) {
      if (current !== target) {
        current = target;
        window.scrollTo(0, current);
        ScrollTrigger.update();
      }
      return;
    }

    current += delta * EASE;
    window.scrollTo(0, current);
    ScrollTrigger.update();
  };

  measure();
  window.addEventListener("wheel", onWheel, { passive: false });
  window.addEventListener("scroll", onScroll, { passive: true });
  window.addEventListener("resize", measure);
  gsap.ticker.add(tick);

  return () => {
    window.removeEventListener("wheel", onWheel);
    window.removeEventListener("scroll", onScroll);
    window.removeEventListener("resize", measure);
    gsap.ticker.remove(tick);
  };
}

export function refreshSmoothScroll() {
  ScrollTrigger.refresh();
}
