import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

gsap.registerPlugin(ScrollTrigger);

const SMOOTHNESS = 3.4;
const WHEEL_GAIN = 0.42;
const SNAP = 0.06;

function normalizeWheelDelta(event: WheelEvent) {
  let delta = event.deltaY;

  if (event.deltaMode === WheelEvent.DOM_DELTA_LINE) {
    delta *= 16;
  } else if (event.deltaMode === WheelEvent.DOM_DELTA_PAGE) {
    delta *= window.innerHeight;
  }

  return delta * WHEEL_GAIN;
}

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
    current = gsap.utils.clamp(0, maxScroll, current);
  };

  const setTarget = (next: number) => {
    measure();
    target = gsap.utils.clamp(0, maxScroll, next);
  };

  const onWheel = (event: WheelEvent) => {
    if (
      event.target instanceof Element &&
      event.target.closest(".horizontal-scroll")
    ) {
      return;
    }

    event.preventDefault();
    setTarget(target + normalizeWheelDelta(event));
  };

  const onScroll = () => {
    measure();
    if (Math.abs(window.scrollY - current) > 2) {
      target = window.scrollY;
      current = window.scrollY;
    }
  };

  const tick = (_time: number, deltaTime: number) => {
    measure();

    const step = 1 - Math.exp(-SMOOTHNESS * deltaTime);
    const delta = target - current;

    if (Math.abs(delta) < SNAP) {
      if (current !== target) {
        current = target;
        window.scrollTo(0, current);
        ScrollTrigger.update();
      }
      return;
    }

    current += delta * step;
    window.scrollTo(0, current);
    ScrollTrigger.update();
  };

  measure();
  ScrollTrigger.addEventListener("refresh", measure);
  window.addEventListener("wheel", onWheel, { passive: false });
  window.addEventListener("scroll", onScroll, { passive: true });
  window.addEventListener("resize", measure);
  gsap.ticker.add(tick);

  return () => {
    ScrollTrigger.removeEventListener("refresh", measure);
    window.removeEventListener("wheel", onWheel);
    window.removeEventListener("scroll", onScroll);
    window.removeEventListener("resize", measure);
    gsap.ticker.remove(tick);
  };
}

export function refreshSmoothScroll() {
  ScrollTrigger.refresh();
}
