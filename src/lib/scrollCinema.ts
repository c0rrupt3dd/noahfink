import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

export interface ScrollCinemaTargets {
  section: HTMLElement;
  horizon: HTMLElement;
  horizonGlow: HTMLElement;
  fragments: HTMLElement[];
  trace: HTMLElement;
}

export function createScrollCinema(targets: ScrollCinemaTargets) {
  gsap.set(targets.horizon, { opacity: 0 });
  gsap.set(targets.horizonGlow, {
    xPercent: -50,
    scaleX: 1,
    scaleY: 1,
    filter: "blur(22px)",
  });
  gsap.set(targets.fragments, {
    opacity: 0,
    y: 28,
    filter: "blur(10px)",
  });
  gsap.set(targets.trace, {
    opacity: 0,
    y: 18,
    xPercent: -50,
    filter: "blur(8px)",
    scale: 1,
  });
  gsap.set(document.documentElement, {
    "--cinema-white": "14%",
    "--cinema-mid": "26%",
    "--cinema-navy": "38%",
    "--cinema-fade": "52%",
  });

  const timeline = gsap.timeline({
    scrollTrigger: {
      trigger: targets.section,
      start: "top top",
      end: "+=340%",
      pin: true,
      scrub: 0.85,
      anticipatePin: 1,
    },
  });

  timeline.addLabel("horizon", 0);
  timeline.addLabel("fragments", 0.26);
  timeline.addLabel("trace", 0.56);
  timeline.addLabel("void", 0.8);

  timeline.to(
    targets.horizon,
    { opacity: 1, duration: 0.1, ease: "power1.out" },
    "horizon",
  );

  timeline.to(
    targets.horizonGlow,
    {
      scaleY: 0.06,
      scaleX: 1.2,
      filter: "blur(5px)",
      duration: 0.26,
      ease: "power2.inOut",
    },
    "horizon",
  );

  timeline.to(
    document.documentElement,
    {
      "--cinema-white": "1.5%",
      "--cinema-mid": "6%",
      "--cinema-navy": "14%",
      "--cinema-fade": "28%",
      duration: 0.26,
      ease: "power2.inOut",
    },
    "horizon",
  );

  timeline.to(
    targets.fragments,
    {
      opacity: 0.7,
      y: 0,
      filter: "blur(0px)",
      duration: 0.07,
      stagger: 0.035,
      ease: "power2.out",
    },
    "fragments",
  );

  timeline.to(
    targets.trace,
    {
      opacity: 0.55,
      y: 0,
      filter: "blur(0px)",
      duration: 0.08,
      ease: "power2.out",
    },
    "fragments+=0.12",
  );

  timeline.to(
    targets.fragments,
    {
      opacity: 0,
      y: -16,
      filter: "blur(8px)",
      duration: 0.1,
      stagger: 0.025,
      ease: "power2.in",
    },
    "trace",
  );

  timeline.to(
    targets.trace,
    {
      opacity: 0.9,
      y: -8,
      scale: 1.06,
      duration: 0.14,
      ease: "power2.out",
    },
    "trace+=0.04",
  );

  timeline.to(
    targets.horizonGlow,
    {
      opacity: 0.35,
      duration: 0.12,
      ease: "power1.in",
    },
    "trace+=0.08",
  );

  timeline.to(
    [targets.horizon, targets.trace],
    {
      opacity: 0,
      duration: 0.2,
      ease: "power2.in",
    },
    "void",
  );

  timeline.to(
    targets.horizonGlow,
    {
      scaleY: 0.02,
      filter: "blur(12px)",
      duration: 0.2,
      ease: "power2.in",
    },
    "void",
  );

  return () => {
    timeline.scrollTrigger?.kill();
    timeline.kill();
    gsap.set(targets.horizon, { clearProps: "opacity" });
    gsap.set(targets.horizonGlow, { clearProps: "all" });
    gsap.set(targets.fragments, { clearProps: "all" });
    gsap.set(targets.trace, { clearProps: "all" });
  };
}

export function refreshScrollCinema() {
  ScrollTrigger.refresh();
}
