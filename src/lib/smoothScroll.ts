import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

gsap.registerPlugin(ScrollTrigger);

const WHEEL_GAIN = 0.48;
const WHEEL_IMPULSE = 16;
const SPRING = 52;
const DAMPING = 14;
const MAX_VELOCITY = 3800;
const MAX_LAG_RATIO = 1.6;
const SNAP = 0.35;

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
  let velocity = 0;
  let maxScroll = 0;
  let ignoreScroll = false;

  const measure = () => {
    maxScroll = Math.max(
      0,
      document.documentElement.scrollHeight - window.innerHeight,
    );
    target = gsap.utils.clamp(0, maxScroll, target);
    current = gsap.utils.clamp(0, maxScroll, current);
  };

  const clampTargetToLag = () => {
    const maxLag = window.innerHeight * MAX_LAG_RATIO;
    target = gsap.utils.clamp(
      current - maxLag,
      current + maxLag,
      gsap.utils.clamp(0, maxScroll, target),
    );
  };

  const setTarget = (next: number) => {
    measure();
    target = gsap.utils.clamp(0, maxScroll, next);
    clampTargetToLag();
  };

  const onWheel = (event: WheelEvent) => {
    if (
      event.target instanceof Element &&
      event.target.closest(".horizontal-scroll")
    ) {
      return;
    }

    event.preventDefault();

    const delta = normalizeWheelDelta(event);
    setTarget(target + delta);
    velocity += delta * WHEEL_IMPULSE;
    velocity = gsap.utils.clamp(-MAX_VELOCITY, MAX_VELOCITY, velocity);
  };

  const onScroll = () => {
    if (ignoreScroll) {
      return;
    }

    measure();

    if (Math.abs(window.scrollY - current) > 2) {
      target = window.scrollY;
      current = window.scrollY;
      velocity = 0;
    }
  };

  const tick = (_time: number, deltaTime: number) => {
    measure();
    clampTargetToLag();

    const gap = target - current;
    velocity += gap * SPRING * deltaTime;
    velocity *= Math.exp(-DAMPING * deltaTime);
    velocity = gsap.utils.clamp(-MAX_VELOCITY, MAX_VELOCITY, velocity);

    current += velocity * deltaTime;
    current = gsap.utils.clamp(0, maxScroll, current);

    if (Math.abs(velocity) < SNAP && Math.abs(gap) < SNAP) {
      current = target;
      velocity = 0;
    }

    ignoreScroll = true;
    window.scrollTo(0, current);
    ScrollTrigger.update();
    requestAnimationFrame(() => {
      ignoreScroll = false;
    });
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
