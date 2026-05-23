import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

gsap.registerPlugin(ScrollTrigger);

const SMOOTHNESS = 4.8;
const WHEEL_GAIN = 0.58;

function isSafari() {
  const ua = navigator.userAgent;

  return (
    /Safari/.test(ua) &&
    !/Chrome|Chromium|CriOS|FxiOS|Edg|OPR|OPiOS/.test(ua)
  );
}

function canUseSmoothScroll() {
  if (isSafari()) {
    return false;
  }

  return window.matchMedia("(hover: hover) and (pointer: fine)").matches;
}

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
  if (!canUseSmoothScroll()) {
    return () => {};
  }

  let target = window.scrollY;
  let current = window.scrollY;
  let maxScroll = 0;
  let lastScrollTo = -1;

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
    if (Math.round(window.scrollY) === lastScrollTo) {
      return;
    }

    measure();
    target = window.scrollY;
    current = window.scrollY;
  };

  const tick = (_time: number, deltaTime: number) => {
    measure();

    const step = 1 - Math.exp(-SMOOTHNESS * deltaTime);
    const delta = target - current;

    if (Math.abs(delta) < 0.08) {
      if (current !== target) {
        current = target;
        lastScrollTo = Math.round(current);
        window.scrollTo(0, current);
        ScrollTrigger.update();
      }
      return;
    }

    current += delta * step;
    lastScrollTo = Math.round(current);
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
