import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

export interface ScrollExperienceTargets {
  hero: HTMLElement;
  cinema: HTMLElement;
  nameStage: HTMLElement;
  navyGlow: HTMLElement;
  navyBlob: HTMLElement;
  fragments: HTMLElement[];
  trace: HTMLElement;
}

export function createScrollExperience(targets: ScrollExperienceTargets) {
  gsap.set(targets.navyGlow, { y: 0, opacity: 1 });
  gsap.set(targets.navyBlob, { xPercent: -50, scaleX: 1, scaleY: 1 });
  gsap.set(targets.fragments, {
    opacity: 0,
    y: 20,
    filter: "blur(8px)",
  });
  gsap.set(targets.trace, {
    opacity: 0,
    y: 16,
    xPercent: -50,
    filter: "blur(8px)",
    scale: 1,
  });

  const heroTimeline = gsap.timeline({
    scrollTrigger: {
      trigger: targets.hero,
      start: "top top",
      end: "bottom top",
      scrub: 0.8,
    },
  });

  heroTimeline.to(
    targets.nameStage,
    {
      y: -72,
      opacity: 0,
      ease: "power2.in",
    },
    0,
  );

  heroTimeline.to(
    targets.navyGlow,
    {
      y: () => -targets.hero.offsetHeight * 0.12,
      ease: "power1.in",
    },
    0,
  );

  const cinemaTimeline = gsap.timeline({
    scrollTrigger: {
      trigger: targets.cinema,
      start: "top top",
      end: "+=300%",
      pin: true,
      scrub: 0.85,
      anticipatePin: 1,
    },
  });

  cinemaTimeline.addLabel("horizon", 0);
  cinemaTimeline.addLabel("fragments", 0.24);
  cinemaTimeline.addLabel("trace", 0.54);
  cinemaTimeline.addLabel("void", 0.78);

  cinemaTimeline.to(
    targets.navyBlob,
    {
      scaleY: 0.055,
      scaleX: 1.18,
      filter: "blur(5px)",
      duration: 0.28,
      ease: "power2.inOut",
    },
    "horizon",
  );

  cinemaTimeline.to(
    document.documentElement,
    {
      "--dome-white": "1.5%",
      "--dome-mid": "6%",
      "--dome-navy": "14%",
      "--dome-fade": "28%",
      duration: 0.28,
      ease: "power2.inOut",
    },
    "horizon",
  );

  cinemaTimeline.to(
    targets.navyGlow,
    {
      y: () => -targets.hero.offsetHeight * 0.18,
      duration: 0.28,
      ease: "power2.inOut",
    },
    "horizon",
  );

  cinemaTimeline.to(
    targets.fragments,
    {
      opacity: 0.72,
      y: 0,
      filter: "blur(0px)",
      duration: 0.08,
      stagger: 0.04,
      ease: "power2.out",
    },
    "fragments",
  );

  cinemaTimeline.to(
    targets.trace,
    {
      opacity: 0.5,
      y: 0,
      filter: "blur(0px)",
      duration: 0.08,
      ease: "power2.out",
    },
    "fragments+=0.1",
  );

  cinemaTimeline.to(
    targets.fragments,
    {
      opacity: 0,
      y: -12,
      filter: "blur(6px)",
      duration: 0.1,
      stagger: 0.025,
      ease: "power2.in",
    },
    "trace",
  );

  cinemaTimeline.to(
    targets.trace,
    {
      opacity: 0.88,
      scale: 1.04,
      duration: 0.14,
      ease: "power2.out",
    },
    "trace+=0.05",
  );

  cinemaTimeline.to(
    [targets.navyGlow, targets.trace],
    {
      opacity: 0,
      duration: 0.2,
      ease: "power2.in",
    },
    "void",
  );

  cinemaTimeline.to(
    targets.navyBlob,
    {
      scaleY: 0.02,
      filter: "blur(14px)",
      duration: 0.2,
      ease: "power2.in",
    },
    "void",
  );

  return () => {
    heroTimeline.scrollTrigger?.kill();
    heroTimeline.kill();
    cinemaTimeline.scrollTrigger?.kill();
    cinemaTimeline.kill();
    gsap.set(targets.navyGlow, { clearProps: "y,opacity" });
    gsap.set(targets.navyBlob, { clearProps: "scale,scaleX,scaleY,filter" });
    gsap.set(targets.nameStage, { clearProps: "y,opacity" });
    gsap.set(targets.fragments, { clearProps: "all" });
    gsap.set(targets.trace, { clearProps: "all" });
  };
}

export function refreshScrollExperience() {
  ScrollTrigger.refresh();
}
